# =====================================================================
# Config.py — configuración general de la aplicación.
#
# Es la configuración del PC CLIENTE (la interfaz). La detección se configura en
# servidor/Config.py, en el PC servidor.
# Aquí están todas las rutas y valores que se pueden ajustar sin tocar el resto
# del código: carpetas, cámara en vivo y carrusel.
# Los usuarios del panel del personal están en la base (ver Negocio/Usuarios.py).
# =====================================================================
import hashlib
import os
import re
import sys

from Negocio import Ajustes

# ---------- Carpetas del proyecto ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))           # carpeta raíz del proyecto
CARPETA_IMAGENES = os.path.join(BASE_DIR, "Style", "Image")     # fotos de referencia de las aves
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")      # cantos de las aves (.mp3)
CARPETA_VOZ = os.path.join(BASE_DIR, "Style", "Voz")            # voces de Kokoro TTS (.wav)
# Voces del narrador (se eligen en Configuración). Cada una guarda sus audios en
# Style/Voz/<voz>/<idioma>/  ·  Nombres de voces de Kokoro-82M: ef_/em_ = español
# femenina/masculina, af_/am_ = inglés (EE. UU.) femenina/masculina.
VOCES_NARRADOR = {
    "mujer": {"es": "ef_dora", "en": "af_heart"},
    "hombre": {"es": "em_alex", "en": "am_michael"},
}
VOZ_INICIAL = "mujer"
CARPETA_FUENTES = os.path.join(BASE_DIR, "Style", "Fonts")      # Montserrat .ttf (opcional)
RUTA_LOGO = os.path.join(BASE_DIR, "Style", "Brand", "logo_colbun.png")
RUTA_ICONO_LOGO = os.path.join(BASE_DIR, "Style", "Brand", "LogoColbunICON.png")   # solo la espiral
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
_VIDEO_LOCAL = os.path.join(BASE_DIR, "Aves4K.mp4")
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

# ---------- Ventana ----------
ANCHO_INICIAL, ALTO_INICIAL = 1100, 720     # tamaño con que abre la ventana
ANCHO_MINIMO, ALTO_MINIMO = 820, 560        # tamaño mínimo permitido
ANCHO_COMPACTO = 980                        # bajo este ancho el menú muestra solo íconos
ANCHO_CAMARA, ALTO_CAMARA = 960, 600        # tamaño con que abre la ventana de la cámara en vivo

# ---------- Modo kiosco (equipo táctil del parque; ver KIOSCO.md) ----------
# Se activa abriendo la app con  python Interfaz.py --kiosco  (lo hace Iniciar_Kiosco.bat):
# pantalla completa y sin Alt+F4, Alt+Tab ni tecla Windows. Sin --kiosco no se bloquea nada.
MODO_KIOSCO = "--kiosco" in sys.argv[1:]
# En modo kiosco, segundos sin tocar la pantalla para cerrar la sesión del personal: el
# panel no debe quedar abierto para el visitante. Se pierde lo que no se haya guardado.
INACTIVIDAD_PANEL_S = 600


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


def obtener_ruta_audio_voz(texto, idioma="es", voz=VOZ_INICIAL):
    """Ruta del .wav pre-generado para `texto` en `idioma` con la `voz` elegida ("mujer" u
    "hombre"), exista o no el archivo: Style/Voz/<voz>/<idioma>/<hash>.wav
    El nombre es un resumen (hash) del texto ya limpio: si el texto cambia aunque sea una
    letra, cambia el archivo y la voz se vuelve a generar. No cambiar esta función, o los
    audios ya generados dejan de encontrarse."""
    if not texto:
        return None
    idioma_norm = "en" if str(idioma).lower().strip().startswith("en") else "es"
    limpio = re.sub(r"[^\w\s.,!?:'’¿¡/·\-()«»\"“”]", " ", str(texto))
    limpio = re.sub(r"\s+", " ", limpio).strip()
    h = hashlib.sha256(f"{idioma_norm}:{limpio}".encode("utf-8")).hexdigest()[:16]
    voz = voz if voz in VOCES_NARRADOR else VOZ_INICIAL
    return os.path.join(CARPETA_VOZ, voz, idioma_norm, f"{h}.wav")
