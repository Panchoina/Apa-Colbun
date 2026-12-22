# =====================================================================
# Detector.py — detección de aves como programa independiente (sin ventanas).
#
# Ejecutar con:   python Detector.py
#
# Lee la cámara IP, corre YOLO, hace la votación y, por cada ave confirmada, guarda
# la foto y registra el avistamiento en PostgreSQL (la foto también va dentro de la
# base, en historial.foto). Sin cámara muestra el video de respaldo, que no se
# analiza ni guarda avistamientos.
#
# Es el programa del PC SERVIDOR. La interfaz (carpeta cliente/, en otro PC) no
# detecta nada: lee los avistamientos desde la base y muestra lo que llega.
#
# En esta carpeta (servidor/) hace falta:
#   - best.pt (o best.engine) y, si no hay cámara, el video de respaldo
#   - la variable DB_PASSWORD (y DB_HOST si la base está en otro PC)
#   - pip install -r requirements.txt
# Para que arranque solo: en Ubuntu/Jetson, detector.service (ver iniciar_detector.sh);
# en Windows, Iniciar_Detector.bat
#
# Además comparte por la red el video que está analizando (Componentes/Transmision.py),
# para que la ventana "en vivo" del cliente muestre lo mismo que ve el detector.
#
# La cámara, el umbral y los votos se pueden cambiar desde el panel del personal del
# PC cliente: se mandan directo a este PC (Componentes/ConfigRemota.py) y se aplican
# al instante, sin reiniciar.
#
# Para detenerlo: Ctrl + C.
# =====================================================================
import queue
import time
# Traemos en variables todo lo que necesitamos de las configuraciones
from Config import (ANCHO_VIDEO, CALIDAD_VIDEO, DETECCIONES_POR_SEGUNDO, DURACION_VOTACION, FPS_VIDEO, INTERVALO_REGISTRO, MODELO, PUERTO_VIDEO, UMBRAL_CONFIANZA, URL_CAMARA, VIDEO_RESPALDO, VOTOS_MINIMOS)
from Componentes.Camara import MotorDeteccion
from Componentes.ConfigRemota import ConfigRemota
from Componentes.Transmision import TransmisionVideo

ORIGENES = {"config_py": "Config.py", "config_py_editado": "Config.py (fue editado desde la última vez)", "panel": "panel del personal (config_deteccion.json)"}
def main():
    # Cámara, umbral y votos: los de Config.py o los últimos que mandó el panel del cliente
    config = ConfigRemota(URL_CAMARA, UMBRAL_CONFIANZA, VOTOS_MINIMOS)
    c = config.obtener()
    print("=" * 60)
    print(" Detector de aves — Parque Angostura")
    print(f" Cámara: {c['url_camara']}")
    print(f" Respaldo: {VIDEO_RESPALDO}")
    print(f" Modelo: {MODELO}")
    print(f" Votación: {c['votos']} votos mínimos en {DURACION_VOTACION} s, umbral {c['umbral']}")
    print(f" (valores tomados de: {ORIGENES[config.origen]})")
    print(" Ctrl + C para detener")
    print("=" * 60)
    # Mandamos las variables para que el motor yolo los tome
    motor = MotorDeteccion(url=c["url_camara"], video_respaldo=VIDEO_RESPALDO, ruta_modelo=MODELO, umbral=c["umbral"], espera_siguiente_votacion=INTERVALO_REGISTRO, duracion_votacion=DURACION_VOTACION, min_votos=c["votos"], detecciones_por_segundo=DETECCIONES_POR_SEGUNDO)
    config.motor = motor                    # desde ahora los cambios del panel se aplican al motor
    motor.iniciar()
    # Mandamos los datos para la transmision del servidor
    transmision = TransmisionVideo(motor, puerto=PUERTO_VIDEO, fps=FPS_VIDEO, calidad=CALIDAD_VIDEO, ancho_max=ANCHO_VIDEO, config=config)
    transmision.iniciar()
    # Contador que cuenta los avistamientos contables
    contador = 0
    try:
        while True:
            # Los avistamientos ya quedaron guardados en la base; aquí solo se informan
            try:
                # Esperamos (máx. 1 s) un avistamiento confirmado por el motor
                ev = motor.eventos.get(timeout=1)
                # Agregamos 1 al contador de avistamientos
                contador += 1
                print(f"[DETECTOR] #{contador} {ev['clase']} a las {ev['momento']:%H:%M:%S}")
            except queue.Empty:
                pass
            # Solo se reinicia si el hilo del motor murió por un error. Si lo que pasa es que
            # no hay cámara ni video de respaldo, el motor sigue vivo y reintenta la cámara solo.
            if not motor.activo():
                print("[ERROR] El motor se detuvo. Se reintenta en 10 segundos…")
                time.sleep(10)
                motor.reiniciar()
    # En el caso que hagamos Control + c
    except KeyboardInterrupt:
        print("\n[INFO] Deteniendo el detector…")
    finally:
        transmision.detener()
        motor.detener()
        time.sleep(0.5)
if __name__ == "__main__":
    main()