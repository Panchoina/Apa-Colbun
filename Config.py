# =====================================================================
# Config.py — SERVIDOR: cámara y detección.
#
# Estos valores los usa Detector.py al arrancar. Si se cambian, hay que cerrar y
# volver a abrir Detector.py (o Iniciar_Detector.bat).
#
# URL_CAMARA, UMBRAL_CONFIANZA y VOTOS_MINIMOS también se cambian desde el panel del
# personal del PC cliente (sin reiniciar nada; quedan en config_deteccion.json). Manda
# el último cambio: si después de usar el panel editas estos valores aquí, al
# reiniciar Detector.py se usan los de este archivo.
# La conexión a la base se configura con variables de entorno (ver Negocio/Database.py).
# =====================================================================
import os
# carpeta servidor/
BASE_DIR = os.path.dirname(os.path.abspath(__file__))           
# Modelo YOLO. Si existe best.engine (el mismo modelo convertido a TensorRT en la Jetson,
# varias veces más rápido) se usa ese; si no, best.pt. Para crearlo, en la Jetson:
#   yolo export model=best.pt format=engine half=True
MODELO = next((r for r in (os.path.join(BASE_DIR, "best.engine"), os.path.join(BASE_DIR, "best.pt"))
               if os.path.isfile(r)), os.path.join(BASE_DIR, "best.pt"))
# URL de la cámara IP. Si no responde, el sistema cambia solo al video de respaldo.
URL_CAMARA = "http://192.168.1.82:8080/video"
# Video que se muestra cuando la cámara IP no está conectada (no se sube a GitHub).
# Solo se muestra: no se analiza ni guarda avistamientos, porque sus aves no son reales.
# Conviene que sea 1080p: un 4K obliga a la Jetson a decodificar 4 veces más píxeles por
# cuadro (en el procesador) sin que se note en la pantalla del cliente. Para convertirlo:
#   ffmpeg -i Aves4K.mp4 -vf scale=1920:-2 -c:v libx264 -crf 20 -an Aves1080.mp4
VIDEO_RESPALDO = os.path.join(BASE_DIR, "Aves4K.mp4")
# Confianza mínima de YOLO para contar una detección (0 a 1)
UMBRAL_CONFIANZA = 0.70
# Segundos de pausa entre un avistamiento confirmado y la siguiente votación
INTERVALO_REGISTRO = 10
# ---------- Votación ----------
# Durante DURACION_VOTACION segundos se cuenta cuántas veces YOLO vio cada especie;
# gana la que más veces apareció, siempre que haya llegado a VOTOS_MINIMOS.
DURACION_VOTACION = 5
VOTOS_MINIMOS = 5
# Cuántas veces por segundo (como máximo) YOLO analiza un cuadro. Es fijo para que
# VOTOS_MINIMOS signifique siempre lo mismo: en 5 s hay como mucho 5 x 10 = 50 votos.
# Si el PC no alcanza esta velocidad, simplemente analiza menos (el video no se ve afectado).
DETECCIONES_POR_SEGUNDO = 10
# Puerto por el que la interfaz (PC cliente) ve el video que analiza el detector:
# http://<IP de este PC>:8090/video (abrirlo en el firewall, ver LEEME.md)
PUERTO_VIDEO = 8090
# ---------- Video que se transmite al cliente ----------
# Ancho máximo en píxeles (1280 = 720p, 1920 = 1080p). Si el video es más chico, no se agranda.
ANCHO_VIDEO = 1280
# Calidad JPEG de cada cuadro (1 a 100). Sobre 85 casi no se nota la diferencia, pero cada
# cuadro pesa mucho más: con 100 la red se satura y el video se entrecorta.
CALIDAD_VIDEO = 85
# Tope de cuadros por segundo. No sirve subirlo sobre los cuadros/s de la cámara o del video.
FPS_VIDEO = 30
