"""Evalúa un modelo YOLO de segmentación (ONNX) sobre el grupo de prueba con la MISMA tubería del backend.

Uso (desde la raíz del repositorio):
    python entrenamiento/evaluar_modelo.py --datos /ruta/datos --modelo backend/modelos/best_seg.onnx \
        --salida entrenamiento/evaluacion_seg-0.1.json

`--datos` es la carpeta que crea el cuaderno (celda 2.3): images/test y labels/test. Las máscaras reales se
buscan con el archivo `mapa_mascaras.json` que deja la misma celda (imagen de prueba -> máscara original).

Métricas (las del Plan de Gestión de la Calidad):
- Por imagen (¿tiene pólipo?): sensibilidad, especificidad, precisión, F1, ROC-AUC, PR-AUC, Brier y ECE.
  La confianza de la imagen es la de su detección más segura; el umbral es el del backend (0,25).
- Detección: mAP@0.5 (AP de todos los puntos, una clase).
- Segmentación: Dice e IoU de la máscara unida del backend frente a la máscara real, en las imágenes
  con pólipo (media por imagen y global por píxeles).
"""
import argparse
import hashlib
import json
import os
import platform
import sys
import time

import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "backend"))
from ia.adaptador_yolo import AdaptadorYOLO  # noqa: E402
from ia.posprocesamiento import a_imagen_original, construir_mascara, decodificar_seg, Caja  # noqa: E402
from ia.preprocesamiento import preprocesar  # noqa: E402


def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def calcular_ece(y, p, bins=10):
    y, p = np.asarray(y, float), np.asarray(p, float)
    bordes, ece = np.linspace(0, 1, bins + 1), 0.0
    for i in range(bins):
        sel = (p >= bordes[i]) & (p <= bordes[i + 1]) if i == 0 else (p > bordes[i]) & (p <= bordes[i + 1])
        if sel.any():
            ece += sel.sum() / len(y) * abs(y[sel].mean() - p[sel].mean())
    return float(ece)


def roc_auc(y, s):
    y, s = np.asarray(y), np.asarray(s, float)
    orden = np.argsort(s)
    rangos = np.empty(len(s)); rangos[orden] = np.arange(1, len(s) + 1)
    for v in np.unique(s):                      # rangos promedio en empates
        m = s == v
        rangos[m] = rangos[m].mean()
    n1, n0 = y.sum(), len(y) - y.sum()
    return float((rangos[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def average_precision(y, s):
    y, s = np.asarray(y), np.asarray(s, float)
    orden = np.argsort(-s, kind="mergesort")
    y = y[orden]
    tp = np.cumsum(y); prec = tp / np.arange(1, len(y) + 1)
    return float((prec * y).sum() / max(y.sum(), 1))


def iou_caja(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-9)


def map50(detecciones, reales):
    """detecciones: [(img, conf, caja)], reales: {img: [cajas]} -> AP@0.5 de todos los puntos."""
    total = sum(len(v) for v in reales.values())
    usados = {k: [False] * len(v) for k, v in reales.items()}
    tp = []
    for img, _, caja in sorted(detecciones, key=lambda d: -d[1]):
        gts, mejor, j = reales.get(img, []), 0.0, -1
        for k, g in enumerate(gts):
            v = iou_caja(caja, g)
            if v > mejor:
                mejor, j = v, k
        if mejor >= 0.5 and not usados[img][j]:
            usados[img][j] = True; tp.append(1)
        else:
            tp.append(0)
    tp = np.array(tp); fp = 1 - tp
    tpc, fpc = np.cumsum(tp), np.cumsum(fp)
    rec = tpc / max(total, 1); prec = tpc / np.maximum(tpc + fpc, 1e-9)
    mrec = np.concatenate([[0], rec, [1]]); mpre = np.concatenate([[1], prec, [0]])
    mpre = np.flip(np.maximum.accumulate(np.flip(mpre)))
    i = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[i + 1] - mrec[i]) * mpre[i + 1]))


def cajas_de_etiqueta(ruta_txt, ancho, alto):
    cajas = []
    for linea in open(ruta_txt).read().split("\n"):
        if linea.strip():
            _, cx, cy, w, h = map(float, linea.split())
            cajas.append([(cx - w / 2) * ancho, (cy - h / 2) * alto, (cx + w / 2) * ancho, (cy + h / 2) * alto])
    return cajas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--datos", required=True)
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--version", default="seg-0.1")
    ap.add_argument("--umbral", type=float, default=0.25)
    ap.add_argument("--iou", type=float, default=0.45)
    ap.add_argument("--grupo", default="test", choices=["test", "val"])
    ap.add_argument("--puntajes", default="", help="CSV opcional con (imagen, real, confianza) para calibrar")
    a = ap.parse_args()

    modelo = AdaptadorYOLO(a.modelo)
    modelo.cargar()
    carpeta, etiquetas = os.path.join(a.datos, "images", a.grupo), os.path.join(a.datos, "labels", a.grupo)
    mapa = json.load(open(os.path.join(a.datos, "mapa_mascaras.json")))
    y, score, dets, reales = [], [], [], {}
    dice, iou_seg, inter_tot, suma_tot, union_tot = [], [], 0, 0, 0
    t0 = time.time()
    archivos = sorted(f for f in os.listdir(carpeta) if not f.startswith("."))
    for n, f in enumerate(archivos, 1):
        img = Image.open(os.path.join(carpeta, f))
        prep = preprocesar(img, modelo.tamano_entrada)
        salida, protos = modelo.ejecutar_seg(prep.tensor)
        xyxy, conf, cls, coefs = decodificar_seg(salida, 0.001, a.iou)
        xyxy = a_imagen_original(xyxy, prep)
        nombre = os.path.splitext(f)[0]
        gt = cajas_de_etiqueta(os.path.join(etiquetas, nombre + ".txt"), prep.ancho, prep.alto)
        y.append(int(bool(gt))); score.append(float(conf.max()) if len(conf) else 0.0)
        reales[nombre] = gt
        orden = np.argsort(conf)[::-1][:300]
        dets += [(nombre, float(conf[i]), xyxy[i].tolist()) for i in orden]
        if gt:
            sel = [i for i in orden if conf[i] >= a.umbral][:20]
            cajas = [Caja(*map(float, xyxy[i]), float(conf[i]), int(cls[i])) for i in sel]
            pred = construir_mascara(coefs[sel], protos, cajas, prep, modelo.tamano_entrada, max_lado=100000) \
                if cajas else np.zeros((prep.alto, prep.ancho), bool)
            real = np.asarray(Image.open(mapa[nombre]).convert("L").resize(pred.shape[::-1], Image.NEAREST)) > 127
            inter, sa, sb = (pred & real).sum(), pred.sum(), real.sum()
            dice.append(2 * inter / (sa + sb) if sa + sb else 1.0)
            iou_seg.append(inter / (sa + sb - inter) if sa + sb - inter else 1.0)
            inter_tot += int(inter); suma_tot += int(sa + sb); union_tot += int(sa + sb - inter)
        if n % 50 == 0:
            print(f"{n}/{len(archivos)} imágenes ({time.time() - t0:.0f} s)", flush=True)

    if a.puntajes:
        with open(a.puntajes, "w") as fp_:
            fp_.write("imagen,real,confianza\n")
            fp_.writelines(f"{f},{yy},{ss:.6f}\n" for f, yy, ss in zip(archivos, y, score))
    y, score = np.array(y), np.array(score)
    pred = (score >= a.umbral).astype(int)
    vp, fp = int(((pred == 1) & (y == 1)).sum()), int(((pred == 1) & (y == 0)).sum())
    vn, fn = int(((pred == 0) & (y == 0)).sum()), int(((pred == 0) & (y == 1)).sum())
    sens, esp, prec = vp / (vp + fn), vn / (vn + fp), vp / max(vp + fp, 1)
    r4 = lambda v: round(float(v), 4)
    resultado = {
        "fecha": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "modelo_version": a.version,
        "modelo_sha256": sha256(a.modelo),
        "grupo": {"test": "test (centro C6)", "val": "val (centro C5)"}[a.grupo] + ", partición por centro del cuaderno",
        "umbral_confianza": a.umbral, "umbral_iou_nms": a.iou,
        "tuberia": "backend/ia: preprocesar -> ONNX Runtime CPU -> decodificar_seg -> construir_mascara",
        "metricas_por_imagen": {
            "imagenes": int(len(y)), "con_polipo": int(y.sum()), "VP": vp, "FP": fp, "VN": vn, "FN": fn,
            "sensibilidad": r4(sens), "especificidad": r4(esp), "precision": r4(prec),
            "F1": r4(2 * prec * sens / (prec + sens)),
            "ROC_AUC": r4(roc_auc(y, score)), "PR_AUC": r4(average_precision(y, score)),
            "brier": r4(np.mean((score - y) ** 2)), "ECE": r4(calcular_ece(y, score)),
        },
        "metricas_deteccion": {"mAP50": r4(map50(dets, reales))},
        "metricas_segmentacion": {
            "imagenes_con_polipo": len(dice),
            "dice_medio": r4(np.mean(dice)), "iou_medio": r4(np.mean(iou_seg)),
            "dice_global": r4(2 * inter_tot / max(suma_tot, 1)), "iou_global": r4(inter_tot / max(union_tot, 1)),
        },
        "entorno": {"python": platform.python_version(), "cpu": platform.processor() or platform.machine(),
                    "segundos": round(time.time() - t0, 1)},
        "aviso": "Resultados experimentales con fines académicos. No constituyen diagnóstico médico.",
    }
    with open(a.salida, "w", encoding="utf-8") as fsal:
        json.dump(resultado, fsal, indent=2, ensure_ascii=False)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
