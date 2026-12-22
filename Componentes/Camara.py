"""
Camara.py — SERVIDOR: motor de detección de aves (sin interfaz). Lo usa Detector.py.

El motor arranca junto con Detector.py y trabaja todo el día:
  * Si la cámara IP está conectada, analiza su video.
  * Si no lo está (o se cae), cambia solo al video de respaldo, y vuelve a la
    cámara apenas se reconecta.
  * El video de respaldo solo se muestra: no se analiza ni genera avistamientos, porque
    sus aves son grabadas y no deben aparecer en el historial como si fueran reales.
  * Cada vez que confirma un ave en la cámara, guarda la foto, registra el avistamiento en
    PostgreSQL y deja un evento en `motor.eventos` (Detector.py lo muestra en consola).

Trabaja con dos hilos:
  * VIDEO (_trabajo): publica cada cuadro apenas llega; de ahí lo toma Transmision.py.
  * YOLO (_bucle_deteccion): analiza el cuadro más reciente y cuenta votos. Si es lento
    se salta cuadros, pero el video que se transmite no se frena.
"""
import datetime
import os
import queue
import threading
import time

import cv2

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

from Negocio.Registro import CLASES_AVE, a_jpeg, guardar_captura, registrar_avistamiento


class FuenteCamara:
    """Entrega cuadros de la cámara IP o, si no hay cámara, del video de respaldo."""

    def __init__(self, url, video_respaldo, intervalo_reconexion=3, timeout_conexion=2000, timeout_lectura=2000, antiguedad_maxima=2.5):
        self.url = url
        self.video_respaldo = video_respaldo
        self.intervalo_reconexion = intervalo_reconexion   # segundos entre intentos de reconexión
        self.timeout_conexion = timeout_conexion           # ms de espera si la cámara está apagada
        self.timeout_lectura = timeout_lectura             # ms de espera si la cámara se corta
        self.antiguedad_maxima = antiguedad_maxima         # s sin cuadros nuevos = cámara caída

        self._lock = threading.Lock()
        self._ultimo_frame = None
        self._ultimo_frame_tiempo = 0.0

    # Hilo que se conecta a la cámara IP y guarda siempre el último cuadro
    def _leer_camara_ip(self, stop_event):
        if not self.url:
            return
        parametros = [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, self.timeout_conexion,
                      cv2.CAP_PROP_READ_TIMEOUT_MSEC, self.timeout_lectura]
        while not stop_event.is_set():
            cap = None
            try:
                cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG, parametros)
                if not cap.isOpened():
                    print("[AVISO] No se pudo conectar con la cámara IP")
                else:
                    print("[OK] Cámara IP conectada")
                    while not stop_event.is_set():
                        ret, frame = cap.read()      # cada read() entrega un arreglo nuevo
                        if not ret or frame is None:
                            print("[AVISO] Se perdió la conexión con la cámara")
                            break
                        with self._lock:
                            self._ultimo_frame = frame
                            self._ultimo_frame_tiempo = time.monotonic()
            except Exception as error:
                print(f"[AVISO] Error de cámara IP: {error}")
            finally:
                if cap is not None:
                    cap.release()
            stop_event.wait(self.intervalo_reconexion)   # reintento (sale al tiro si se detuvo)
        print("[INFO] Hilo de cámara IP finalizado")

    def _abrir_respaldo(self):
        """Abre el video de respaldo. Devuelve (captura o None, segundos entre cuadros)."""
        video = cv2.VideoCapture(self.video_respaldo)
        if not video.isOpened():
            video.release()
            print(f"[AVISO] Sin video de respaldo ({self.video_respaldo}): solo cámara IP")
            return None, 1 / 30
        fps = video.get(cv2.CAP_PROP_FPS)
        return video, 1 / (fps if fps and 1 <= fps <= 120 else 30)

    def iterar_frames(self, stop_event):
        """Generador: entrega (cuadro, estado) con estado connected | fallback | error."""
        respaldo, pausa_respaldo = self._abrir_respaldo()
        threading.Thread(target=self._leer_camara_ip, args=(stop_event,), daemon=True).start()
        ultimo_ok = time.monotonic()        # última vez que hubo imagen de la cámara
        ultimo_entregado = 0.0              # marca de tiempo del último cuadro de cámara entregado
        proximo_respaldo = time.monotonic() # cuándo toca el siguiente cuadro del respaldo
        try:
            while not stop_event.is_set():
                with self._lock:
                    frame_camara = self._ultimo_frame
                    tiempo_frame = self._ultimo_frame_tiempo
                ahora = time.monotonic()

                # 1) Cámara con imagen reciente: se entregan solo cuadros NUEVOS
                if frame_camara is not None and ahora - tiempo_frame <= self.antiguedad_maxima:
                    ultimo_ok = proximo_respaldo = ahora
                    if tiempo_frame != ultimo_entregado:
                        ultimo_entregado = tiempo_frame
                        yield frame_camara, "connected"
                    else:
                        time.sleep(0.003)       # todavía no llega el siguiente cuadro
                    continue

                # 2) Sin cámara ni respaldo: tras 5 s se avisa "error" (la cámara se sigue reintentando)
                if respaldo is None:
                    if ahora - ultimo_ok > 5:
                        yield None, "error"
                        time.sleep(0.5)
                    else:
                        time.sleep(0.05)
                    continue

                # 3) Sin cámara: video de respaldo a su velocidad real, en bucle
                if proximo_respaldo > ahora:
                    time.sleep(proximo_respaldo - ahora)
                proximo_respaldo = max(proximo_respaldo + pausa_respaldo, time.monotonic() - 0.1)
                ret, frame = respaldo.read()
                if not ret:                     # terminó: vuelve al principio
                    respaldo.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = respaldo.read()
                if ret:
                    yield frame, "fallback"
                else:
                    time.sleep(0.05)
        finally:
            if respaldo is not None:
                respaldo.release()
                print("[INFO] Video de respaldo liberado")


class MotorDeteccion:
    def __init__(self, url, video_respaldo, ruta_modelo, umbral=0.70, duracion_votacion=5, espera_siguiente_votacion=10, min_votos=5, detecciones_por_segundo=10):
        self.url = url
        self.video_respaldo = video_respaldo
        self.ruta_modelo = ruta_modelo
        self.umbral = umbral
        # Votación: durante `duracion_votacion` segundos se cuentan las detecciones de cada
        # especie; gana la que más apareció, si llegó a `min_votos`.
        self.duracion_votacion = duracion_votacion
        self.espera_siguiente_votacion = espera_siguiente_votacion
        self.min_votos = min_votos
        self.pausa_deteccion = 1 / detecciones_por_segundo

        self.eventos = queue.Queue()        # avistamientos confirmados (los lee Detector.py)

        self._lock = threading.Lock()
        self._nuevo = threading.Condition(self._lock)   # avisa cuando llega un cuadro nuevo
        self._n_frame = 0                               # sube con cada cuadro nuevo
        self._frame = None
        self._estado = "idle"
        self._stop = threading.Event()
        self._hilo = None

        self.model = None
        self._modelo_intentado = False
        self._gpu = False                   # .pt en tarjeta NVIDIA: media precisión

        self.fin_espera = 0.0               # hasta cuándo dura la pausa tras un avistamiento
        self._nueva_votacion(time.monotonic())

    # ---------- control ----------
    def iniciar(self):
        if self.activo():
            return
        self._stop = threading.Event()
        self._hilo = threading.Thread(target=self._trabajo, args=(self._stop,), daemon=True)
        self._hilo.start()

    def detener(self):
        self._stop.set()

    def reiniciar(self):
        self.detener()
        self._hilo = None
        self.iniciar()

    def activo(self):
        """True mientras el hilo del motor sigue corriendo."""
        return self._hilo is not None and self._hilo.is_alive()

    def configurar(self, url=None, umbral=None, votos=None):
        """Cambia parámetros en caliente (los manda el panel del personal vía ConfigRemota).
        Umbral y votos rigen al tiro; si cambia la cámara, se reconecta."""
        if umbral is not None:
            self.umbral = umbral
        if votos is not None:
            self.min_votos = votos
        if url is not None and url != self.url:
            self.url = url
            self.reiniciar()

    def obtener_estado(self):
        """Último cuadro (BGR) y su origen: connected | fallback | error | idle."""
        with self._lock:
            return self._frame, self._estado

    def esperar_frame(self, n_anterior, timeout=1.0):
        """Espera (hasta `timeout` s) un cuadro distinto del `n_anterior`.
        Devuelve (cuadro BGR, estado, número del cuadro). Lo usa Transmision.py."""
        with self._lock:
            if self._n_frame == n_anterior:
                self._nuevo.wait(timeout)
            return self._frame, self._estado, self._n_frame

    # ---------- modelo ----------
    def _cargar_modelo(self):
        if self._modelo_intentado:
            return
        self._modelo_intentado = True
        if YOLO is None:
            print("[AVISO] Falta ultralytics: se transmite el video sin detección.")
            return
        if not os.path.isfile(self.ruta_modelo):
            print(f"[AVISO] No se encontró el modelo {self.ruta_modelo}: se transmite el video sin detección.")
            return
        try:
            self.model = YOLO(self.ruta_modelo)
            print("[INFO] Clases del modelo:", self.model.names)
        except Exception as error:
            print(f"[ERROR] No se pudo cargar el modelo: {error}")
            return
        faltan = [n for n in self.model.names.values() if n not in CLASES_AVE]
        if faltan:
            print(f"[AVISO] Clases del modelo que no están en CLASES_AVE (se ignoran): {faltan}")
        # Con tarjeta NVIDIA, YOLO corre en la GPU. Sin GPU, usa la mitad de los núcleos
        # para dejar procesador libre al video y a la transmisión.
        if self.ruta_modelo.endswith(".engine"):
            print("[INFO] Detección con TensorRT (best.engine) en la GPU")
            return                          # la precisión ya quedó fijada al exportarlo
        try:
            import torch
            if torch.cuda.is_available():
                self._gpu = True            # .pt en GPU: media precisión (más rápido, mismas detecciones)
                print(f"[INFO] Detección en GPU: {torch.cuda.get_device_name(0)}")
            else:
                torch.set_num_threads(max(2, (os.cpu_count() or 4) // 2))
                print(f"[INFO] Detección en CPU ({torch.get_num_threads()} hilos)")
                if os.path.exists("/etc/nv_tegra_release"):
                    print("[AVISO] Esto es una Jetson, pero PyTorch no ve la GPU: probablemente se "
                          "instaló el torch normal de pip. Hay que instalar el de NVIDIA para JetPack "
                          "(ver requirements.txt).")
        except Exception as error:
            print(f"[AVISO] No se pudo configurar PyTorch: {error}")

    # ---------- hilo del video ----------
    def _trabajo(self, stop):
        self._cargar_modelo()
        if self.model is not None:
            threading.Thread(target=self._bucle_deteccion, args=(stop,), daemon=True).start()
        try:
            fuente = FuenteCamara(self.url, self.video_respaldo)
            for frame, estado in fuente.iterar_frames(stop):
                if stop.is_set():
                    break
                with self._lock:
                    self._frame = frame
                    self._estado = estado
                    if frame is not None:
                        self._n_frame += 1
                    self._nuevo.notify_all()
        except Exception as error:
            print(f"[ERROR] Motor de detección: {error}")
            with self._lock:
                if self._stop is stop:
                    self._estado = "error"
        finally:
            with self._lock:
                if self._stop is stop and self._estado != "error":
                    self._frame = None
                    self._estado = "idle"
                self._nuevo.notify_all()

    # ---------- hilo de YOLO ----------
    def _bucle_deteccion(self, stop):
        visto = 0
        en_respaldo = False
        while not stop.is_set():
            with self._lock:
                if self._n_frame == visto:
                    self._nuevo.wait(0.5)
                frame, n, estado = self._frame, self._n_frame, self._estado
            if frame is None or n == visto:
                continue
            visto = n
            inicio = time.monotonic()
            # Solo la cámara genera avistamientos. Con el video de respaldo se borran los votos
            # pendientes, y al volver la cámara la votación parte de cero.
            if estado != "connected":
                if not en_respaldo:
                    en_respaldo = True
                    print("[INFO] Video de respaldo en pantalla: no se registran avistamientos")
                self._nueva_votacion(inicio)
                stop.wait(self.pausa_deteccion)
                continue
            if en_respaldo:
                en_respaldo = False
                print("[INFO] Cámara en pantalla: se vuelven a registrar avistamientos")
            # Durante la pausa entre avistamientos no se corre YOLO: ahorra procesador
            if inicio >= self.fin_espera:
                try:
                    self._detectar(frame, inicio)
                except Exception as error:
                    print(f"[ERROR] Durante la detección: {error}")
            pausa = self.pausa_deteccion - (time.monotonic() - inicio)
            if pausa > 0:
                stop.wait(pausa)

    def _detectar(self, frame, ahora):
        """Corre YOLO sobre el cuadro y suma un voto por cada ave detectada.
        Al visitante se le muestra el video limpio: sin recuadros ni nombres."""
        if self.inicio_votacion < self.fin_espera:      # recién terminó la pausa
            self._nueva_votacion(ahora)
        # conf=umbral: YOLO mismo descarta lo que está bajo el umbral
        opciones = {"verbose": False, "conf": self.umbral}
        if self._gpu:
            opciones["half"] = True
        cajas = self.model(frame, **opciones)[0].boxes
        for clase_id, confianza, caja in zip(cajas.cls.tolist(), cajas.conf.tolist(), cajas.xyxy.tolist()):
            clase = self.model.names[int(clase_id)]
            if clase in CLASES_AVE:                     # una clase sin id_ave no puede ganar
                self._votar(clase, confianza, caja, frame)
        self._cerrar_votacion_si_corresponde(ahora)

    # ---------- votación ----------
    def _nueva_votacion(self, ahora):
        self.inicio_votacion = ahora
        self.votos = {}
        self.mejor = {}                     # mejor foto (mayor confianza) de cada especie

    def _votar(self, clase, confianza, caja, frame):
        self.votos[clase] = self.votos.get(clase, 0) + 1
        actual = self.mejor.get(clase)
        if actual is None or confianza > actual["confianza"]:
            self.mejor[clase] = {"imagen": self._recortar(frame, caja), "confianza": confianza}

    def _cerrar_votacion_si_corresponde(self, ahora):
        if ahora - self.inicio_votacion < self.duracion_votacion:
            return
        if self.votos:
            ganadora = max(self.votos, key=self.votos.get)
            votos = self.votos[ganadora]
            if votos >= self.min_votos:
                print(f"[VOTACIÓN] Ganadora: {ganadora} ({votos} votos)")
                datos = self.mejor[ganadora]
                # Guardar y registrar en un hilo aparte para no frenar la detección
                threading.Thread(target=self._guardar_avistamiento,
                                 args=(ganadora, datos["imagen"], datos["confianza"]),
                                 daemon=True).start()
                self.fin_espera = ahora + self.espera_siguiente_votacion
            else:
                print(f"[VOTACIÓN] {ganadora}: {votos} votos (mínimo {self.min_votos}), se descarta")
        self._nueva_votacion(ahora)

    def _guardar_avistamiento(self, clase, imagen, confianza):
        foto = a_jpeg(imagen)               # se codifica una sola vez: para el archivo y la base
        archivo = guardar_captura(clase, foto)
        registrar_avistamiento(clase, confianza, urlimagen=archivo, foto=foto)
        self.eventos.put({"clase": clase, "momento": datetime.datetime.now()})

    @staticmethod
    def _recortar(frame, caja, margen=0.5, ratio=4 / 3):
        """Recorta el ave con margen, en proporción 4:3, para que la foto se vea bien."""
        alto, ancho = frame.shape[:2]
        x1, y1, x2, y2 = caja
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        cw = max((x2 - x1) * (1 + 2 * margen), 160.0)
        ch = max((y2 - y1) * (1 + 2 * margen), 120.0)
        if cw / ch < ratio:
            cw = ch * ratio
        else:
            ch = cw / ratio
        if cw > ancho:
            cw = float(ancho)
            ch = cw / ratio
        if ch > alto:
            ch = float(alto)
            cw = ch * ratio
        ox = min(max(cx - cw / 2, 0), ancho - cw)
        oy = min(max(cy - ch / 2, 0), alto - ch)
        recorte = frame[int(oy):int(oy + ch), int(ox):int(ox + cw)]
        return recorte.copy() if recorte.size else frame.copy()
