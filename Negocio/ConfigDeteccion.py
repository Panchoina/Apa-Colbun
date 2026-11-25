# =====================================================================
# Negocio/ConfigDeteccion.py — CLIENTE: cambiar la detección que corre en el servidor.
#
# El panel del personal manda la IP de la cámara, el umbral y los votos DIRECTO al
# PC servidor, por el mismo puerto del video (8090). El servidor los aplica al
# instante y responde con la configuración que quedó (ver servidor/Componentes/
# ConfigRemota.py):
#     GET  http://<servidor>:8090/config   leer
#     POST http://<servidor>:8090/config   cambiar (firmado)
#
# El envío va FIRMADO con la contraseña de la base (variable DB_PASSWORD, la misma en
# los dos PC): así nadie más en la red puede cambiar la cámara. La contraseña no viaja
# por la red, solo una firma hecha con ella.
# =====================================================================
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urlunsplit

from Negocio import Ajustes

UMBRAL_MIN, UMBRAL_MAX = 0.05, 0.99
VOTOS_MIN, VOTOS_MAX = 1, 100
TIMEOUT_S = 5


class ErrorServidor(Exception):
    """No se pudo hablar con el servidor, o el servidor rechazó el cambio."""


def validar(url_camara, umbral, votos):
    """Revisa y normaliza los valores (mismas reglas que el servidor)."""
    url_camara = str(url_camara or "").strip()
    if not url_camara or any(c.isspace() for c in url_camara):
        raise ValueError("La dirección de la cámara no es válida")
    umbral = round(float(umbral), 2)
    if not UMBRAL_MIN <= umbral <= UMBRAL_MAX:
        raise ValueError(f"El umbral debe estar entre {UMBRAL_MIN} y {UMBRAL_MAX}")
    votos = int(votos)
    if not VOTOS_MIN <= votos <= VOTOS_MAX:
        raise ValueError(f"Los votos deben estar entre {VOTOS_MIN} y {VOTOS_MAX}")
    return {"url_camara": url_camara, "umbral": umbral, "votos": votos}


def ip_de_url(url):
    """http://192.168.1.82:8080/video -> 192.168.1.82"""
    try:
        return urlsplit(str(url)).hostname or str(url)
    except ValueError:
        return str(url)


def url_con_ip(url_actual, texto):
    """Cambia solo la IP de la dirección de la cámara (mantiene protocolo, puerto,
    usuario y ruta). Si `texto` ya es una dirección completa (tiene "://"), se usa tal cual.
    Si trae puerto ("192.168.1.90:8081"), también se cambia el puerto."""
    texto = str(texto or "").strip()
    if not texto or "://" in texto:
        return texto
    p = urlsplit(url_actual or "http://localhost:8080/video")
    usuario = p.netloc.rsplit("@", 1)[0] + "@" if "@" in p.netloc else ""
    destino = texto if ":" in texto else texto + (f":{p.port}" if p.port else "")
    return urlunsplit((p.scheme or "http", usuario + destino, p.path, p.query, p.fragment))


def _url():
    return f"http://{Ajustes.ip_servidor()}:{Ajustes.PUERTO_VIDEO}/config"


def _pedir(peticion):
    """Hace la petición y devuelve el JSON de respuesta (o lanza ErrorServidor)."""
    try:
        with urllib.request.urlopen(peticion, timeout=TIMEOUT_S) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:        # el servidor respondió, pero con un error
        try:
            mensaje = json.loads(error.read().decode("utf-8")).get("mensaje")
        except Exception:
            mensaje = None
        raise ErrorServidor(mensaje or f"El servidor respondió con error {error.code}")
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise ErrorServidor(f"No hay conexión con el servidor ({error})")


def leer():
    """Configuración que está usando el servidor: {"url_camara", "umbral", "votos"}."""
    return validar(**_pedir(_url())["config"])


def guardar(url_camara, umbral, votos):
    """Manda la configuración al servidor; devuelve la que quedó aplicada allá."""
    valores = validar(url_camara, umbral, votos)
    clave = os.environ.get("DB_PASSWORD", "")
    if not clave:
        raise ErrorServidor("Falta la variable DB_PASSWORD en este PC")
    cuerpo = json.dumps(valores).encode("utf-8")
    tiempo = str(int(time.time()))
    firma = hmac.new(clave.encode("utf-8"), tiempo.encode() + b"." + cuerpo,
                     hashlib.sha256).hexdigest()
    peticion = urllib.request.Request(_url(), data=cuerpo, method="POST", headers={
        "Content-Type": "application/json", "X-Tiempo": tiempo, "X-Firma": firma})
    return validar(**_pedir(peticion)["config"])
