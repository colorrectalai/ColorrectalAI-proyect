"""Recuperación de contraseña por correo.

POST /api/v1/recuperaciones            pide el enlace para el correo registrado        (202)
POST /api/v1/recuperaciones/confirmar  fija la nueva contraseña con el token del enlace (200)

- La respuesta a la solicitud es la misma exista o no la cuenta, para no revelar qué correos están
  registrados.
- El token viaja solo en el correo. En la base se guarda su SHA-256, vence a los VIGENCIA_MIN minutos
  y se puede usar una sola vez. Al pedir uno nuevo se anulan los anteriores.
- Máximo MAX_POR_HORA solicitudes por cuenta en una hora.
"""
import hashlib
import os
import secrets

from fastapi import APIRouter
from starlette.concurrency import run_in_threadpool

from . import correo
from .errores import ErrorAPI
from .esquemas import ConfirmarRecuperacion, Mensaje, SolicitudRecuperacion
from .seguridad import hash_contrasena
from .usuarios import _CORREO, _datos_invalidos, _engine, _normalizar_correo

router = APIRouter(prefix="/api/v1", tags=["usuarios"])

VIGENCIA_MIN = 30
MAX_POR_HORA = 3
MENSAJE_SOLICITUD = ("Si el correo está registrado, te enviamos un enlace para crear una nueva contraseña. "
                     f"Revisa tu bandeja de entrada y la carpeta de spam. El enlace vence en {VIGENCIA_MIN} minutos.")


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _url_frontend() -> str:
    return (os.getenv("URL_FRONTEND", "").strip() or "http://localhost:5173").rstrip("/")


def _contenido(nombre: str, enlace: str) -> tuple[str, str, str]:
    asunto = "Recupera tu contraseña de ColorrectalAI"
    texto = (f"Hola, {nombre}:\n\nRecibimos una solicitud para cambiar la contraseña de tu cuenta de ColorrectalAI.\n"
             f"Abre este enlace para crear una nueva (vence en {VIGENCIA_MIN} minutos):\n\n{enlace}\n\n"
             "Si no la pediste, ignora este correo: tu contraseña no cambia.\n\n"
             "ColorrectalAI es un proyecto académico y experimental; no es un dispositivo médico.")
    html = (f"<p>Hola, {nombre}:</p><p>Recibimos una solicitud para cambiar la contraseña de tu cuenta de "
            f"<b>ColorrectalAI</b>.</p><p><a href=\"{enlace}\" style=\"display:inline-block;padding:10px 18px;"
            "background:#0b6fbf;color:#fff;border-radius:6px;text-decoration:none\">Crear nueva contraseña</a></p>"
            f"<p>El enlace vence en {VIGENCIA_MIN} minutos y solo se puede usar una vez. Si no la pediste, ignora "
            "este correo: tu contraseña no cambia.</p><p style=\"color:#667;font-size:12px\">ColorrectalAI es un "
            "proyecto académico y experimental; no es un dispositivo médico.</p>")
    return asunto, texto, html


def _solicitar(datos: SolicitudRecuperacion) -> Mensaje:
    from sqlalchemy import text
    from sqlalchemy.exc import OperationalError
    direccion = _normalizar_correo(datos.correo)
    if len(direccion) > 120 or not _CORREO.match(direccion):
        raise _datos_invalidos("Escriba un correo electrónico válido.")
    if not correo.configurado():
        raise ErrorAPI(503, "CORREO_NO_DISPONIBLE",
                       "La recuperación de contraseña no está disponible en este momento. Intente más tarde.")
    envio = None
    try:
        with _engine().begin() as c:
            fila = c.execute(text("SELECT id_usuario, nombre_completo FROM usuario WHERE correo = :correo AND activo"),
                             {"correo": direccion}).first()
            if fila:
                recientes = c.execute(text(
                    "SELECT COUNT(*) FROM recuperacion_contrasena WHERE id_usuario = :id "
                    "AND creado_en > CURRENT_TIMESTAMP - INTERVAL '1 hour'"), {"id": fila.id_usuario}).scalar_one()
                if recientes < MAX_POR_HORA:
                    token = secrets.token_urlsafe(32)
                    c.execute(text("UPDATE recuperacion_contrasena SET usado_en = CURRENT_TIMESTAMP "
                                   "WHERE id_usuario = :id AND usado_en IS NULL"), {"id": fila.id_usuario})
                    c.execute(text(
                        "INSERT INTO recuperacion_contrasena (id_usuario, hash_token, expira_en) VALUES "
                        f"(:id, :hash, CURRENT_TIMESTAMP + INTERVAL '{VIGENCIA_MIN} minutes')"),
                        {"id": fila.id_usuario, "hash": _hash_token(token)})
                    envio = (fila.nombre_completo.split()[0], f"{_url_frontend()}/restablecer?token={token}")
    except OperationalError:
        raise ErrorAPI(503, "BASE_NO_DISPONIBLE", "No se pudo conectar con la base de datos. Intente más tarde.")
    if envio:
        correo.enviar(direccion, *_contenido(*envio))
    return Mensaje(mensaje=MENSAJE_SOLICITUD)


def _confirmar(datos: ConfirmarRecuperacion) -> Mensaje:
    from sqlalchemy import text
    from sqlalchemy.exc import OperationalError
    if not 8 <= len(datos.contrasena) <= 128:
        raise _datos_invalidos("La contraseña debe tener entre 8 y 128 caracteres.")
    invalido = ErrorAPI(400, "ENLACE_INVALIDO",
                        "El enlace no es válido, ya se usó o venció. Solicita uno nuevo desde «¿Olvidaste tu contraseña?».")
    if not datos.token or len(datos.token) > 200:
        raise invalido
    try:
        with _engine().begin() as c:
            fila = c.execute(text(
                "SELECT r.id_recuperacion, r.id_usuario FROM recuperacion_contrasena r "
                "JOIN usuario u ON u.id_usuario = r.id_usuario "
                "WHERE r.hash_token = :hash AND r.usado_en IS NULL AND r.expira_en > CURRENT_TIMESTAMP AND u.activo "
                "FOR UPDATE OF r"), {"hash": _hash_token(datos.token)}).first()
            if not fila:
                raise invalido
            c.execute(text("UPDATE usuario SET hash_contrasena = :clave WHERE id_usuario = :id"),
                      {"clave": hash_contrasena(datos.contrasena), "id": fila.id_usuario})
            c.execute(text("UPDATE recuperacion_contrasena SET usado_en = CURRENT_TIMESTAMP "
                           "WHERE id_usuario = :id AND usado_en IS NULL"), {"id": fila.id_usuario})
    except OperationalError:
        raise ErrorAPI(503, "BASE_NO_DISPONIBLE", "No se pudo conectar con la base de datos. Intente más tarde.")
    return Mensaje(mensaje="Tu contraseña se actualizó. Ya puedes iniciar sesión con la nueva.")


@router.post("/recuperaciones", response_model=Mensaje, status_code=202)
async def solicitar_recuperacion(datos: SolicitudRecuperacion):
    return await run_in_threadpool(_solicitar, datos)


@router.post("/recuperaciones/confirmar", response_model=Mensaje)
async def confirmar_recuperacion(datos: ConfirmarRecuperacion):
    return await run_in_threadpool(_confirmar, datos)
