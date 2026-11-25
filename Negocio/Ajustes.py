# =====================================================================
# Negocio/Ajustes.py — CLIENTE: dónde está el PC servidor.
#
# La IP del servidor se usa para dos cosas:
#   * la base de datos (PostgreSQL, puerto 5432) -> Negocio/Database.py
#   * el video en vivo que transmite Detector.py -> http://<ip>:8090/video
#
# Se cambia desde la app: Configuración → Zona del personal → Conexión con el servidor.
# Queda guardada en servidor.json (en esta carpeta). Si ese archivo no existe se usa la
# variable de entorno DB_HOST y, si tampoco está, "localhost".
# =====================================================================
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # carpeta cliente/
ARCHIVO = os.path.join(BASE_DIR, "servidor.json")
PUERTO_VIDEO = 8090


def ip_servidor():
    """IP (o nombre) del PC servidor."""
    try:
        with open(ARCHIVO, encoding="utf-8") as archivo:
            ip = str(json.load(archivo).get("ip", "")).strip()
            if ip:
                return ip
    except (OSError, ValueError, AttributeError):
        pass
    return os.getenv("DB_HOST", "").strip() or "localhost"


def guardar_ip(ip):
    """Guarda la IP del servidor en servidor.json. Lanza ValueError si no es válida."""
    ip = str(ip).strip()
    if not ip or any(c.isspace() for c in ip) or "/" in ip or ":" in ip:
        raise ValueError("IP no válida")
    with open(ARCHIVO, "w", encoding="utf-8") as archivo:
        json.dump({"ip": ip}, archivo, ensure_ascii=False, indent=2)
    return ip


def url_video(ip=None):
    """Dirección del video que transmite el servidor."""
    return f"http://{ip or ip_servidor()}:{PUERTO_VIDEO}/video"


def url_estado(ip=None):
    return f"http://{ip or ip_servidor()}:{PUERTO_VIDEO}/estado"
