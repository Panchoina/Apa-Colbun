"""
Transmision.py — SERVIDOR: comparte por la red el video que está analizando YOLO.

Así la ventana "en vivo" del PC cliente muestra EXACTAMENTE las mismas imágenes que
ve el detector (de la cámara IP o del video de respaldo), y las tarjetas de
"nuevo avistamiento" coinciden con lo que el visitante está viendo.

Funciona como una cámara IP más (video MJPEG por HTTP), así que el cliente lo abre
con OpenCV igual que antes:
    http://<IP del servidor>:8090/video    el video
    http://<IP del servidor>:8090/estado   {"estado": "connected" | "fallback" | "error" | "idle"}
    http://<IP del servidor>:8090/config   cámara, umbral y votos (GET leer, POST cambiar;
                                           ver Componentes/ConfigRemota.py)

El video viaja al ritmo real de la cámara (o del video de respaldo): cada cuadro se
manda apenas el motor lo publica. YOLO corre aparte (Camara.py), así que una detección
lenta ya no entrecorta el video. Mientras alguien mira, YOLO analiza hasta ~30 cuadros
por segundo; si nadie mira, unos 4.
"""
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

_LIMITE = b"cuadro"


class TransmisionVideo:
    def __init__(self, motor, puerto=8090, fps=30, calidad=75, ancho_max=960, config=None):
        self.motor = motor
        self.config = config            # ConfigRemota (cambios desde el panel del cliente)
        self.puerto = puerto
        self.fps = fps
        self.calidad = calidad
        self.ancho_max = ancho_max      # se achica el video para que viaje liviano por la red

        self._lock = threading.Lock()
        self._jpeg = None               # último cuadro del motor ya convertido a JPEG
        self._n = 0                     # número (del motor) del cuadro que está en _jpeg
        self._espectadores = 0
        self._servidor = None

    # ---------- arranque / cierre ----------
    def iniciar(self):
        transmision = self

        class Manejador(_Manejador):
            dueno = transmision

        self._servidor = ThreadingHTTPServer(("0.0.0.0", self.puerto), Manejador)
        self._servidor.daemon_threads = True
        threading.Thread(target=self._servidor.serve_forever, daemon=True).start()
        print(f"[OK] Video para la interfaz en http://<IP de este PC>:{self.puerto}/video")

    def detener(self):
        if self._servidor is not None:
            self._servidor.shutdown()
            self._servidor.server_close()

    # ---------- cuadros ----------
    def cuadro(self, n_anterior, timeout=1.0):
        """Espera un cuadro nuevo del motor y lo devuelve en JPEG con su número. Se codifica
        una sola vez aunque haya varios PC mirando."""
        frame, _, n = self.motor.esperar_frame(n_anterior, timeout)
        with self._lock:
            if frame is not None and n != self._n:
                self._n = n
                alto, ancho = frame.shape[:2]
                if ancho > self.ancho_max:
                    escala = self.ancho_max / ancho
                    frame = cv2.resize(frame, (self.ancho_max, int(alto * escala)),
                                       interpolation=cv2.INTER_AREA)
                ok, datos = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.calidad])
                if ok:
                    self._jpeg = datos.tobytes()
            return self._jpeg, self._n

    def _espectador(self, delta):
        with self._lock:
            self._espectadores += delta
            mirando = self._espectadores > 0
        self.motor.visible = mirando     # con alguien mirando, el motor va a ~30 cuadros/s
        return mirando


class _Manejador(BaseHTTPRequestHandler):
    dueno = None                         # la TransmisionVideo (se completa en iniciar)

    def do_GET(self):
        ruta = self.path.split("?")[0].rstrip("/")
        if ruta == "/estado":
            self._json(200, {"estado": self.dueno.motor.obtener_estado()[1]})
        elif ruta == "/video":
            self._video()
        elif ruta == "/config" and self.dueno.config is not None:
            self._json(200, {"config": self.dueno.config.obtener()})
        else:
            self.send_error(404)

    def do_POST(self):
        ruta = self.path.split("?")[0].rstrip("/")
        if ruta != "/config" or self.dueno.config is None:
            self.send_error(404)
            return
        try:
            largo = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            largo = -1
        if not 0 < largo <= 10_000:
            self._json(400, {"mensaje": "Mensaje vacío o demasiado grande"})
            return
        cuerpo = self.rfile.read(largo)
        codigo, respuesta = self.dueno.config.recibir(
            cuerpo, self.headers.get("X-Tiempo"), self.headers.get("X-Firma"), self.client_address[0])
        self._json(codigo, respuesta)

    def _json(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _video(self):
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=" + _LIMITE.decode())
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()
        dueno = self.dueno
        try:   # enviar cada cuadro al tiro, sin que TCP lo retenga esperando juntar más datos
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        dueno._espectador(+1)
        print(f"[INFO] Interfaz mirando el video: {self.client_address[0]}")
        enviado = -1
        ultimo_envio = 0.0
        intervalo_min = 0.8 / dueno.fps      # tope de cuadros/s (con margen para no saltar cuadros)
        try:
            while True:
                # Se queda esperando hasta que el motor publique un cuadro nuevo
                jpeg, n = dueno.cuadro(enviado)
                if jpeg is None or n == enviado:
                    continue
                falta = intervalo_min - (time.monotonic() - ultimo_envio)
                if falta > 0:
                    time.sleep(falta)        # luego se manda el cuadro más reciente
                    continue
                enviado = n
                ultimo_envio = time.monotonic()
                self.wfile.write(b"--" + _LIMITE + b"\r\n"
                                 b"Content-Type: image/jpeg\r\n"
                                 b"Content-Length: " + str(len(jpeg)).encode() + b"\r\n\r\n"
                                 + jpeg + b"\r\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass                         # la interfaz cerró la ventana o se cortó la red
        finally:
            dueno._espectador(-1)
            print(f"[INFO] Interfaz dejó de mirar el video: {self.client_address[0]}")

    def log_message(self, formato, *args):
        pass                             # sin una línea por cada petición en la consola
