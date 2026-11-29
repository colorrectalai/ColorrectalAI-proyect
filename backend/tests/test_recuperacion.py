"""Recuperación de contraseña por correo.

Las pruebas de integración usan PostgreSQL (TEST_DATABASE_URL) y reemplazan el envío real del correo.
"""
from urllib.parse import parse_qs, urlparse

import pytest

from api import correo, recuperacion
from tests.test_usuarios_bd import cliente_bd, requiere_bd  # noqa: F401  (fixture compartida)

USUARIO = {"nombre": "Ana Pérez", "correo": "ana@correo.co", "contrasena": "ClaveInicial1",
           "acepta_aviso": True, "tipo_usuario": "Estudiante"}


@pytest.fixture
def buzon(monkeypatch):
    enviados = []
    monkeypatch.setenv("CORREO_REMITENTE", "colorrectalai@correo.co")
    monkeypatch.setenv("BREVO_API_KEY", "clave-de-prueba")
    monkeypatch.setenv("URL_FRONTEND", "https://app.ejemplo.co/")
    monkeypatch.setattr(correo, "enviar", lambda destino, asunto, texto, html: enviados.append(
        {"destino": destino, "asunto": asunto, "texto": texto, "html": html}) or True)
    return enviados


def _token(mensaje):
    enlace = next(p for p in mensaje["texto"].split() if p.startswith("https://"))
    assert urlparse(enlace).path == "/restablecer"
    return parse_qs(urlparse(enlace).query)["token"][0]


# ---------------- Sin base de datos ----------------
def test_sin_configuracion_de_correo_responde_503(cliente, monkeypatch):
    for v in ("CORREO_REMITENTE", "BREVO_API_KEY", "SMTP_HOST", "SMTP_USUARIO", "SMTP_CONTRASENA"):
        monkeypatch.delenv(v, raising=False)
    r = cliente.post("/api/v1/recuperaciones", json={"correo": "ana@correo.co"})
    assert r.status_code == 503 and r.json()["error"]["codigo"] == "CORREO_NO_DISPONIBLE"


def test_correo_invalido_responde_422(cliente):
    r = cliente.post("/api/v1/recuperaciones", json={"correo": "no-es-un-correo"})
    assert r.status_code == 422 and r.json()["error"]["codigo"] == "DATOS_INVALIDOS"


def test_contrasena_corta_al_confirmar_responde_422(cliente):
    r = cliente.post("/api/v1/recuperaciones/confirmar", json={"token": "x", "contrasena": "corta"})
    assert r.status_code == 422


def test_configurado_acepta_brevo_o_smtp(monkeypatch):
    for v in ("BREVO_API_KEY", "SMTP_HOST", "SMTP_USUARIO", "SMTP_CONTRASENA"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("CORREO_REMITENTE", "a@b.co")
    assert not correo.configurado()
    monkeypatch.setenv("BREVO_API_KEY", "k")
    assert correo.configurado()
    monkeypatch.delenv("BREVO_API_KEY")
    for v, x in (("SMTP_HOST", "smtp.x.co"), ("SMTP_USUARIO", "u"), ("SMTP_CONTRASENA", "p")):
        monkeypatch.setenv(v, x)
    assert correo.configurado()


def test_envio_fallido_no_revela_detalles(monkeypatch, caplog):
    monkeypatch.setenv("BREVO_API_KEY", "k")
    monkeypatch.setattr(correo, "_por_brevo", lambda *a: (_ for _ in ()).throw(OSError("secreto")))
    assert correo.enviar("a@b.co", "s", "t", "<p>t</p>") is False
    assert "secreto" not in caplog.text and "a@b.co" not in caplog.text


def test_contenido_del_correo_incluye_enlace_y_aviso():
    asunto, texto, html = recuperacion._contenido("Ana", "https://x.co/restablecer?token=abc")
    assert "contraseña" in asunto.lower()
    assert "https://x.co/restablecer?token=abc" in texto and "https://x.co/restablecer?token=abc" in html
    assert "no es un dispositivo médico" in texto


# ---------------- Integración con PostgreSQL ----------------
@requiere_bd
def test_flujo_completo_de_recuperacion(cliente_bd, buzon):
    assert cliente_bd.post("/api/v1/usuarios", json=USUARIO).status_code == 201
    r = cliente_bd.post("/api/v1/recuperaciones", json={"correo": "  ANA@correo.co "})
    assert r.status_code == 202 and len(buzon) == 1 and buzon[0]["destino"] == "ana@correo.co"
    token = _token(buzon[0])
    assert "https://app.ejemplo.co/restablecer?token=" in buzon[0]["texto"]

    r = cliente_bd.post("/api/v1/recuperaciones/confirmar", json={"token": token, "contrasena": "ClaveNueva22"})
    assert r.status_code == 200
    assert cliente_bd.post("/api/v1/sesiones", json={"correo": "ana@correo.co", "contrasena": "ClaveNueva22"}).status_code == 200
    assert cliente_bd.post("/api/v1/sesiones", json={"correo": "ana@correo.co", "contrasena": "ClaveInicial1"}).status_code == 401

    # El mismo enlace no sirve dos veces.
    r = cliente_bd.post("/api/v1/recuperaciones/confirmar", json={"token": token, "contrasena": "OtraClave333"})
    assert r.status_code == 400 and r.json()["error"]["codigo"] == "ENLACE_INVALIDO"


@requiere_bd
def test_correo_no_registrado_responde_igual_y_no_envia(cliente_bd, buzon):
    r = cliente_bd.post("/api/v1/recuperaciones", json={"correo": "nadie@correo.co"})
    assert r.status_code == 202 and r.json()["mensaje"] == recuperacion.MENSAJE_SOLICITUD
    assert buzon == []


@requiere_bd
def test_token_guardado_solo_como_hash_y_anterior_se_anula(cliente_bd, buzon):
    from sqlalchemy import text
    from api import db
    cliente_bd.post("/api/v1/usuarios", json=USUARIO)
    cliente_bd.post("/api/v1/recuperaciones", json={"correo": "ana@correo.co"})
    cliente_bd.post("/api/v1/recuperaciones", json={"correo": "ana@correo.co"})
    viejo, nuevo = _token(buzon[0]), _token(buzon[1])
    with db.obtener_engine().connect() as c:
        hashes = [f.hash_token for f in c.execute(text("SELECT hash_token FROM recuperacion_contrasena"))]
    assert viejo not in hashes and nuevo not in hashes and len(hashes) == 2
    assert cliente_bd.post("/api/v1/recuperaciones/confirmar",
                           json={"token": viejo, "contrasena": "ClaveNueva22"}).status_code == 400
    assert cliente_bd.post("/api/v1/recuperaciones/confirmar",
                           json={"token": nuevo, "contrasena": "ClaveNueva22"}).status_code == 200


@requiere_bd
def test_token_vencido_no_sirve(cliente_bd, buzon):
    from sqlalchemy import text
    from api import db
    cliente_bd.post("/api/v1/usuarios", json=USUARIO)
    cliente_bd.post("/api/v1/recuperaciones", json={"correo": "ana@correo.co"})
    with db.obtener_engine().begin() as c:
        c.execute(text("UPDATE recuperacion_contrasena SET creado_en = creado_en - INTERVAL '2 hours', "
                       "expira_en = CURRENT_TIMESTAMP - INTERVAL '1 minute'"))
    r = cliente_bd.post("/api/v1/recuperaciones/confirmar", json={"token": _token(buzon[0]), "contrasena": "ClaveNueva22"})
    assert r.status_code == 400


@requiere_bd
def test_limite_de_solicitudes_por_hora(cliente_bd, buzon):
    cliente_bd.post("/api/v1/usuarios", json=USUARIO)
    for _ in range(recuperacion.MAX_POR_HORA + 2):
        assert cliente_bd.post("/api/v1/recuperaciones", json={"correo": "ana@correo.co"}).status_code == 202
    assert len(buzon) == recuperacion.MAX_POR_HORA


def test_envio_por_brevo_arma_la_solicitud(monkeypatch):
    import json
    capturado = {}

    class Resp:
        status = 201
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def falso_urlopen(pedido, timeout):
        capturado.update(url=pedido.full_url, cabeceras=dict(pedido.header_items()), cuerpo=json.loads(pedido.data))
        return Resp()

    monkeypatch.setenv("BREVO_API_KEY", "clave-brevo")
    monkeypatch.setenv("CORREO_REMITENTE", "colorrectalai@correo.co")
    monkeypatch.setattr(correo.urllib.request, "urlopen", falso_urlopen)
    assert correo.enviar("ana@correo.co", "Asunto", "texto", "<p>html</p>")
    assert capturado["url"] == "https://api.brevo.com/v3/smtp/email"
    assert capturado["cabeceras"]["Api-key"] == "clave-brevo"
    assert capturado["cuerpo"]["to"] == [{"email": "ana@correo.co"}]
    assert capturado["cuerpo"]["sender"]["email"] == "colorrectalai@correo.co"


def test_envio_por_smtp_usa_starttls_y_login(monkeypatch):
    llamadas = []

    class SMTPFalso:
        def __init__(self, host, puerto, timeout): llamadas.append(("conectar", host, puerto))
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def starttls(self, context): llamadas.append(("starttls",))
        def login(self, u, p): llamadas.append(("login", u))
        def send_message(self, msg): llamadas.append(("enviar", msg["To"], msg["Subject"]))

    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    for v, x in (("SMTP_HOST", "smtp.correo.co"), ("SMTP_PUERTO", "587"), ("SMTP_USUARIO", "u@correo.co"),
                 ("SMTP_CONTRASENA", "p"), ("CORREO_REMITENTE", "u@correo.co")):
        monkeypatch.setenv(v, x)
    monkeypatch.setattr(correo.smtplib, "SMTP", SMTPFalso)
    assert correo.enviar("ana@correo.co", "Asunto", "texto", "<p>html</p>")
    assert llamadas == [("conectar", "smtp.correo.co", 587), ("starttls",), ("login", "u@correo.co"),
                        ("enviar", "ana@correo.co", "Asunto")]
