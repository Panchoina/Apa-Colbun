# =====================================================================
# Detector.py — detección de aves como programa independiente (sin ventanas).
#
# Ejecutar con:   python Detector.py
#
# Lee la cámara IP (o el video de respaldo), corre YOLO, hace la votación y, por
# cada ave confirmada, guarda la foto y registra el avistamiento en PostgreSQL
# (la foto también va dentro de la base, en historial.foto).
#
# Sirve para separar la detección de la interfaz: puede correr en el mismo PC o en
# otro (por ejemplo, uno junto a la cámara). La app del visitante, con
# MODO_DETECCION = "separado" en Config.py, solo lee la base y muestra lo que llega.
#
# En el PC donde corra este programa hace falta:
#   - best.pt y, si no hay cámara, Aves.mp4 en la carpeta del proyecto
#   - las variables DB_PASSWORD y, si la base está en otro PC, DB_HOST
#   - pip install opencv-python ultralytics supervision psycopg[binary]
#
# Para detenerlo: Ctrl + C.
# =====================================================================
import queue
import time

from Config import INTERVALO_REGISTRO, UMBRAL_CONFIANZA, URL_CAMARA, VIDEO_RESPALDO
from Componentes.Camara import MotorDeteccion


def main():
    print("=" * 60)
    print(" Detector de aves — Parque Angostura")
    print(f" Cámara: {URL_CAMARA}")
    print(f" Respaldo: {VIDEO_RESPALDO}")
    print(" Ctrl + C para detener")
    print("=" * 60)
    motor = MotorDeteccion(url=URL_CAMARA, video_respaldo=VIDEO_RESPALDO, umbral=UMBRAL_CONFIANZA,
                           espera_siguiente_votacion=INTERVALO_REGISTRO, detectar=True)
    motor.iniciar()
    contador = 0
    try:
        while True:
            # Los avistamientos ya quedaron guardados en la base; aquí solo se informan
            try:
                ev = motor.eventos.get(timeout=1)
                contador += 1
                print(f"[DETECTOR] #{contador} {ev['clase']} a las {ev['momento']:%H:%M:%S}")
            except queue.Empty:
                pass
            _, estado = motor.obtener_estado()
            if estado == "error":
                print("[ERROR] El motor se detuvo. Se reintenta en 10 segundos…")
                time.sleep(10)
                motor.reiniciar()
    except KeyboardInterrupt:
        print("\n[INFO] Deteniendo el detector…")
    finally:
        motor.detener()
        time.sleep(0.5)


if __name__ == "__main__":
    main()
