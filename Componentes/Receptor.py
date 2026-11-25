# =====================================================================
# Componentes/Receptor.py — avistamientos que llegan desde el PC servidor.
#
# La detección corre en el servidor (Detector.py) y este PC no usa YOLO: este
# receptor revisa la base de datos cada pocos segundos y, por cada
# avistamiento nuevo, deja un evento en la MISMA cola que usaba el motor
# (motor.eventos). Así la interfaz muestra la tarjeta de "nuevo avistamiento" sin
# saber si el ave la detectó este PC u otro.
# =====================================================================
import threading

import numpy as np

try:
    import cv2
except ImportError:
    cv2 = None

from Negocio import Historial


class ReceptorAvistamientos:
    def __init__(self, cola, cada_segundos=3):
        self.cola = cola                            # donde se dejan los eventos (motor.eventos)
        self.cada = cada_segundos
        self._stop = threading.Event()
        self._ultimo = None                         # id del último avistamiento ya avisado

    def iniciar(self):
        threading.Thread(target=self._trabajo, daemon=True).start()

    def detener(self):
        self._stop.set()

    def reiniciar(self):
        """Se cambió el servidor: se vuelve a anotar dónde quedó SU base (sin anunciar
        como nuevos los avistamientos que ya tenía)."""
        self._ultimo = None

    def _trabajo(self):
        while not self._stop.is_set():
            try:
                if self._ultimo is None:
                    # Al arrancar solo se anota dónde quedó la base: los avistamientos
                    # anteriores no se anuncian como "nuevos"
                    self._ultimo = Historial.ultimo_id_historial()
                    print(f"[INFO] Esperando avistamientos del servidor (último id {self._ultimo})")
                else:
                    for av in Historial.avistamientos_nuevos(self._ultimo):
                        self._ultimo = av["id"]
                        self.cola.put({
                            "clase": av["clase"],
                            "id_ave": av["id_ave"],
                            "ruta": av["urlimagen"],
                            "imagen": self._decodificar(av["foto"]),
                            "momento": av["momento"],
                        })
                        print(f"[INFO] Avistamiento recibido: {av['clase']} (id {av['id']})")
            except Exception as error:
                print(f"[AVISO] No se pudieron revisar los avistamientos: {error}")
            self._stop.wait(self.cada)

    @staticmethod
    def _decodificar(foto):
        """Bytes JPEG -> imagen de OpenCV (la tarjeta la muestra igual que una captura local)."""
        if not foto or cv2 is None:
            return None
        return cv2.imdecode(np.frombuffer(foto, dtype=np.uint8), cv2.IMREAD_COLOR)
