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
# URL de la cámara IP. Si no responde, el sistema cambia solo al video de respaldo.
URL_CAMARA = "http://192.168.1.82:8080/video"
# Video que se analiza cuando la cámara IP no está conectada (no se sube a GitHub)
VIDEO_RESPALDO = os.path.join(BASE_DIR, "Aves.mp4")
# Confianza mínima de YOLO para contar una detección (0 a 1)
UMBRAL_CONFIANZA = 0.70
# Segundos de pausa entre un avistamiento confirmado y la siguiente votación
INTERVALO_REGISTRO = 10
# ---------- Votación ----------
# Durante DURACION_VOTACION segundos se cuenta cuántas veces YOLO vio cada especie;
# gana la que más veces apareció, siempre que haya llegado a VOTOS_MINIMOS.
DURACION_VOTACION = 5
VOTOS_MINIMOS = 5
# Puerto por el que la interfaz (PC cliente) ve el video que analiza el detector:
# http://<IP de este PC>:8090/video (abrirlo en el firewall, ver LEEME.md)
PUERTO_VIDEO = 8090