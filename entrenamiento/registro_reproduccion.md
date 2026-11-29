# Registro de reproducción del entrenamiento (CP-16, RNF-018.1)

Lo completa un integrante **distinto** de quien entrenó el modelo, siguiendo solo `README.md`.

| Campo | Valor |
|---|---|
| Modelo reproducido | baseline-0.1 (`registro_experimento.json`) |
| Quién reprodujo | Juan Stevan |
| Fecha | 28/11/2026 22:01 a 29/11/2026 04:05 (6 h 04 min de entrenamiento) |
| Commit del repositorio usado | 8830f3f (develop) |
| Entorno (Colab, GPU) | Equipo local sin GPU: Intel Core i7-10510U (8 hilos), Linux, Python 3.12, torch 2.14.1+cpu, ultralytics 8.4.208 |
| Semilla / épocas / tamaño | 42 / 10 / 640 |
| mAP@0.5 registrado | 0.7277 |
| mAP@0.5 obtenido | 0.7203 (prueba, centro C6; 520 imágenes) |
| Diferencia (≤ 0.02) | 0.0074 |
| ¿Cumple? | Sí |
| Observaciones | Se ejecutaron sin cambios las celdas 0, 2.5 y 2.6 del cuaderno (entrenamiento con C1–C4, validación C5, prueba C6). Detección en prueba: precisión 0.7249 (registrada 0.8261), recall 0.6331 (0.6264), mAP@0.5:0.95 0.5520 (0.5420). Por imagen con umbral 0.25: sensibilidad 0.8084 (0.8378), especificidad 0.9027 (0.7876), F1 0.8809 (0.8834), ROC-AUC 0.9299 (0.9009), PR-AUC 0.9796 (0.9708), ECE 0.2891 (0.2563). Las diferencias en precisión y especificidad se atribuyen a entrenar en CPU en lugar de GPU (operaciones no deterministas distintas); el criterio de RNF-018.1 se cumple. |
