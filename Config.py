# =====================================================================
# Config.py — configuración general de la aplicación.
#
# Aquí están todas las rutas y valores que se pueden ajustar sin tocar el resto
# del código: carpetas, cámara, detección, carrusel y acceso del personal.
# =====================================================================
import hashlib
import os
import re

# ---------- Carpetas del proyecto ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))           # carpeta raíz del proyecto
CARPETA_IMAGENES = os.path.join(BASE_DIR, "Style", "Image")     # fotos de referencia de las aves
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")      # cantos de las aves (.mp3)
CARPETA_FUENTES = os.path.join(BASE_DIR, "Style", "Fonts")      # Montserrat .ttf (opcional)
CARPETA_VOZ = os.path.join(BASE_DIR, "Style", "Voz")          # voces de Kokoro TTS (.wav)
RUTA_LOGO = os.path.join(BASE_DIR, "Style", "Brand", "logo_colbun.png")

# ---------- Cámara y detección (valores iniciales) ----------
# El personal puede cambiarlos en caliente desde el panel de administrador.
# URL de la cámara IP. Si no responde, el sistema cambia solo al video de respaldo.
URL_CAMARA = "http://192.168.1.82:8080/video"
# Video que se analiza cuando la cámara IP no está conectada (no se sube a GitHub)
VIDEO_RESPALDO = os.path.join(BASE_DIR, "Aves.mp4")
# Confianza mínima de YOLO para contar una detección (0 a 1)
UMBRAL_CONFIANZA = 0.70
# Segundos de pausa entre un avistamiento confirmado y la siguiente votación
INTERVALO_REGISTRO = 10

# ---------- Carrusel de la ficha del ave ----------
# Se muestra como máximo una foto del día cada N minutos.
# OJO: está en 1 para pruebas; en producción volver a 60.
INTERVALO_CARRUSEL_MIN = 1

# ---------- Pasaporte de aves (juego del visitante) ----------
# Respuestas correctas (de 5) necesarias en la trivia para ganar el sello de un ave
SELLO_MIN_ACIERTOS = 4
# Segundos sin que nadie toque la pantalla para borrar el pasaporte y volver al inicio
INACTIVIDAD_REINICIO_S = 180

# ---------- Acceso del personal ----------
# Credenciales provisorias del panel de administrador.
# Pendiente: validar contra PostgreSQL con la contraseña hasheada.
ADMIN_USER = "admin"
ADMIN_PASS = "admin"

# ---------- Ventana ----------
ANCHO_INICIAL, ALTO_INICIAL = 1100, 720     # tamaño con que abre la ventana
ANCHO_MINIMO, ALTO_MINIMO = 820, 560        # tamaño mínimo permitido
ANCHO_COMPACTO = 980                        # bajo este ancho el menú muestra solo íconos
ANCHO_CAMARA, ALTO_CAMARA = 960, 600        # tamaño con que abre la ventana de la cámara en vivo


def obtener_ruta_sonido(nombre_archivo):
    """Ruta completa del sonido de un ave (o None si el archivo no existe).
    Acepta un nombre de archivo de Style/Sound o una ruta absoluta."""
    if not nombre_archivo:
        return None
    if os.path.isabs(nombre_archivo):
        ruta = nombre_archivo
    else:
        ruta = os.path.join(CARPETA_SONIDOS, nombre_archivo)
    return ruta if os.path.isfile(ruta) else None


def obtener_ruta_audio_voz(texto, idioma="es"):
    """Ruta completa del archivo .wav pre-generado para `texto` en `idioma`.
    Devuelve la ruta (exista o no el archivo)."""
    if not texto:
        return None
    idioma_norm = "en" if str(idioma).lower().strip().startswith("en") else "es"
    limpio = re.sub(r"[^\w\s.,!?:'’¿¡/·\-()«»\"“”]", " ", str(texto))
    limpio = re.sub(r"\s+", " ", limpio).strip()
    h = hashlib.sha256(f"{idioma_norm}:{limpio}".encode("utf-8")).hexdigest()[:16]
    return os.path.join(CARPETA_VOZ, idioma_norm, f"{h}.wav")
