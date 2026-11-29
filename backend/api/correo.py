"""Envío de correos de la API (recuperación de contraseña). Solo biblioteca estándar.

Dos formas de enviar, según las variables de entorno:
- BREVO_API_KEY: API HTTPS de Brevo. Sirve en Railway, que bloquea el SMTP saliente en sus planes
  de prueba y Hobby. El remitente (CORREO_REMITENTE) debe estar verificado en Brevo.
- SMTP_HOST, SMTP_USUARIO y SMTP_CONTRASENA: servidor SMTP con STARTTLS (por ejemplo Gmail con una
  contraseña de aplicación). Útil en local.

Si no hay ninguna, `configurado()` devuelve False y la API responde 503 CORREO_NO_DISPONIBLE.
"""
import json
import logging
import os
import smtplib
import ssl
import urllib.request
from email.message import EmailMessage

log = logging.getLogger("colorrectalai.correo")
NOMBRE_REMITENTE = "ColorrectalAI"


def _env(nombre: str, defecto: str = "") -> str:
    return os.getenv(nombre, defecto).strip()


def configurado() -> bool:
    return bool(_env("CORREO_REMITENTE") and (_env("BREVO_API_KEY") or
                                              (_env("SMTP_HOST") and _env("SMTP_USUARIO") and _env("SMTP_CONTRASENA"))))


def _por_brevo(destino: str, asunto: str, texto: str, html: str) -> None:
    cuerpo = json.dumps({
        "sender": {"name": NOMBRE_REMITENTE, "email": _env("CORREO_REMITENTE")},
        "to": [{"email": destino}],
        "subject": asunto,
        "textContent": texto,
        "htmlContent": html,
    }).encode("utf-8")
    pedido = urllib.request.Request("https://api.brevo.com/v3/smtp/email", data=cuerpo, method="POST",
                                    headers={"api-key": _env("BREVO_API_KEY"), "Content-Type": "application/json",
                                             "Accept": "application/json"})
    with urllib.request.urlopen(pedido, timeout=15) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Brevo respondió {resp.status}")


def _por_smtp(destino: str, asunto: str, texto: str, html: str) -> None:
    msg = EmailMessage()
    msg["From"] = f"{NOMBRE_REMITENTE} <{_env('CORREO_REMITENTE')}>"
    msg["To"] = destino
    msg["Subject"] = asunto
    msg.set_content(texto)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(_env("SMTP_HOST"), int(_env("SMTP_PUERTO", "587")), timeout=15) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(_env("SMTP_USUARIO"), _env("SMTP_CONTRASENA"))
        s.send_message(msg)


def enviar(destino: str, asunto: str, texto: str, html: str) -> bool:
    """Envía el correo. Devuelve False (y lo registra sin datos personales) si falla."""
    try:
        if _env("BREVO_API_KEY"):
            _por_brevo(destino, asunto, texto, html)
        else:
            _por_smtp(destino, asunto, texto, html)
        return True
    except Exception as e:                      # el detalle técnico no llega al usuario
        log.error("No se pudo enviar el correo de recuperación: %s", type(e).__name__)
        return False
