# =====================================================================
# Config.py — configuración general de la aplicación.
#
# Es la configuración del PC CLIENTE (la interfaz). La detección se configura en
# servidor/Config.py, en el PC servidor.
# Aquí están todas las rutas y valores que se pueden ajustar sin tocar el resto
# del código: carpetas, cámara en vivo, carrusel y acceso del personal.
# =====================================================================
import hashlib
import os
import re

from Negocio import Ajustes

# ---------- Carpetas del proyecto ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))           # carpeta raíz del proyecto
CARPETA_IMAGENES = os.path.join(BASE_DIR, "Style", "Image")     # fotos de referencia de las aves
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")      # cantos de las aves (.mp3)
CARPETA_VOZ = os.path.join(BASE_DIR, "Style", "Voz")            # voces de Kokoro TTS (.wav)
CARPETA_FUENTES = os.path.join(BASE_DIR, "Style", "Fonts")      # Montserrat .ttf (opcional)
RUTA_LOGO = os.path.join(BASE_DIR, "Style", "Brand", "logo_colbun.png")
# Foto de fondo de la portada del inicio (paisaje del humedal). Si no existe, se usa
# la foto de un ave.
RUTA_PORTADA = os.path.join(BASE_DIR, "Style", "Brand", "portada_humedal.jpg")

# ---------- Avistamientos (llegan desde el PC servidor por la base de datos) ----------
# Cada cuántos segundos la app revisa si llegaron avistamientos nuevos
REVISION_AVISTAMIENTOS_S = 3

# ---------- Cámara en vivo ----------
# La ventana "en vivo" muestra el video que transmite el PC servidor (Detector.py): son
# las mismas imágenes que analiza YOLO, así el video y los avistamientos coinciden.
# La IP del servidor se cambia desde la app (Zona del personal → Conexión con el
# servidor) y queda guardada en servidor.json (ver Negocio/Ajustes.py).
URL_CAMARA = Ajustes.url_video()
# Si el servidor no responde, se muestra este video local (solo para mirar: aquí no se
# detecta nada). Si el archivo no está, se muestra un aviso de error.
_VIDEO_LOCAL = os.path.join(BASE_DIR, "Aves.mp4")
VIDEO_RESPALDO = _VIDEO_LOCAL if os.path.isfile(_VIDEO_LOCAL) else ""
# Solo para mostrarlos en el panel de administrador. Los valores que usa la detección
# están en servidor/Config.py.
UMBRAL_CONFIANZA = 0.70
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
    """Ruta del .wav pre-generado para `texto` en `idioma` (exista o no el archivo).
    El nombre es un resumen (hash) del texto ya limpio: si el texto cambia aunque sea una
    letra, cambia el archivo y la voz se vuelve a generar. No cambiar esta función, o los
    audios ya generados dejan de encontrarse."""
    if not texto:
        return None
    idioma_norm = "en" if str(idioma).lower().strip().startswith("en") else "es"
    limpio = re.sub(r"[^\w\s.,!?:'’¿¡/·\-()«»\"“”]", " ", str(texto))
    limpio = re.sub(r"\s+", " ", limpio).strip()
    h = hashlib.sha256(f"{idioma_norm}:{limpio}".encode("utf-8")).hexdigest()[:16]
    return os.path.join(CARPETA_VOZ, idioma_norm, f"{h}.wav")
