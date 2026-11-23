"""
Camara.py — SERVIDOR: motor de detección de aves (sin interfaz). Lo usa Detector.py.

El motor arranca solo junto con la aplicación y trabaja todo el día:
  * Si la cámara IP está conectada, analiza su video.
  * Si no lo está (o se cae), cambia solo al video de respaldo, y vuelve a la
    cámara apenas se reconecta. No hay botones de iniciar ni de detener.
  * Cada vez que confirma un ave, guarda la foto, registra el avistamiento en
    PostgreSQL y deja un evento en `motor.eventos` para que la interfaz muestre
    la tarjeta de "nuevo avistamiento".
La interfaz pide el cuadro ya listo para mostrar con `obtener_vista()`.
"""
import datetime
import os
import queue
import threading
import time

import cv2

try:
    import supervision as sv
except ImportError:
    sv = None
try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

from Negocio.Registro import CLASES_AVE, foto_a_bytes, guardar_captura, registrar_avistamiento

# Carpeta raíz del proyecto (aquí debe estar best.pt).
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FuenteCamara:
    # TRAEMOS LOS DATOS DE INTERFAZ.PY
    def __init__(self, url, video_respaldo, intervalo_reconexion=3, timeout_conexion=2000, timeout_lectura=2000, antiguedad_maxima=2.5):
        # Guardamos todo en variables
        self.url = url
        self.video_respaldo = video_respaldo
        self.intervalo_reconexion = intervalo_reconexion
        self.timeout_conexion = timeout_conexion
        self.timeout_lectura = timeout_lectura
        self.antiguedad_maxima = antiguedad_maxima

        self._lock = threading.Lock()
        self._ultimo_frame = None
        self._ultimo_frame_tiempo = 0.0

    # CONEXION + LEER LOS FRAMES DE LA CÁMARA CON OPENCV
    def _leer_camara_ip(self, stop_event):
        while not stop_event.is_set():
            # Comprobamos si la url existe
            if not self.url:
                return
            # Variable para almacenar el objeto de cv2
            cap = None
            try:
                parametros = [
                    # Tiempo máximo de espera si la cámara está apagada
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                    self.timeout_conexion,
                    # Tiempo máximo de espera si la cámara se desconecta
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                    self.timeout_lectura
                ]
                # Establecemos la conexion con la cámara
                cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG, parametros)
                # Si la cámara no responde
                if not cap.isOpened():
                    print("[AVISO] No se pudo conectar con la cámara IP")
                else:
                    print("[OK] Cámara IP conectada")
                    # Bucle para leer los frame de la cámara
                    while not stop_event.is_set():
                        ret, frame = cap.read()
                        # Verificamos si hubo un problema
                        if not ret or frame is None:
                            print("[AVISO] Se perdió la conexión con la cámara")
                            break
                        # Almacenamos el ultimo fotograma
                        with self._lock:
                            self._ultimo_frame = frame
                            self._ultimo_frame_tiempo = time.monotonic()
            except Exception as error:
                print(f"[AVISO] Error de cámara IP: {error}")
            # Liberamos los recursos de cap
            finally:
                if cap is not None:
                    cap.release()
            # Si no la detuvimos nosotros, intentamos reconectarla
            if not stop_event.is_set():
                stop_event.wait(self.intervalo_reconexion)
        print("[INFO] Hilo de cámara IP finalizado")
    # VERIFICAR QUE MEDIO AUDIOVISUAL SE USARA (CÁMARA O VIDEO DE RESPALDO)
    def iterar_frames(self, stop_event):
        # Abrimos el video de respaldo y lo dejamos en una variable
        fallback = cv2.VideoCapture(self.video_respaldo)
        # Si no está, se sigue igual: se usa solo la cámara IP y, si tampoco responde,
        # se informa "error" (Detector.py reinicia el motor y vuelve a intentar).
        fps_respaldo = 30.0
        if not fallback.isOpened():
            fallback.release()
            fallback = None
            print(f"[AVISO] Sin video de respaldo ({self.video_respaldo}): solo cámara IP")
        else:
            # El video de respaldo se reproduce a su velocidad real (ni en cámara lenta
            # cuando YOLO es lento, ni acelerado cuando es rápido).
            fps = fallback.get(cv2.CAP_PROP_FPS)
            if fps and 1 <= fps <= 120:
                fps_respaldo = fps
        pausa_respaldo = 1.0 / fps_respaldo
        # Creamos un hilo que correra leer_camara_ip
        hilo_camara = threading.Thread(
            target=self._leer_camara_ip,
            args=(stop_event,),
            daemon=True
        )
        hilo_camara.start()
        ultimo_ok = time.monotonic()        # última vez que hubo imagen de la cámara
        ultimo_entregado = 0.0              # marca de tiempo del último cuadro de cámara entregado
        proximo_respaldo = time.monotonic() # cuándo toca el siguiente cuadro del respaldo

        try:
            while not stop_event.is_set():
                frame_camara = None
                tiempo_frame = 0.0
                # Obtenemos el ultimo fotograma de la cámara
                with self._lock:
                    if self._ultimo_frame is not None:
                        frame_camara = self._ultimo_frame
                        tiempo_frame = self._ultimo_frame_tiempo
                # ¿Podemos seguir usando la cámara? Hay frame y es reciente
                ahora = time.monotonic()
                if frame_camara is not None and ahora - tiempo_frame <= self.antiguedad_maxima:
                    ultimo_ok = ahora
                    proximo_respaldo = ahora
                    if tiempo_frame != ultimo_entregado:
                        # Solo se entregan cuadros NUEVOS, al ritmo real de la cámara
                        ultimo_entregado = tiempo_frame
                        yield frame_camara.copy(), "connected"
                    else:
                        time.sleep(0.003)       # todavía no llega el siguiente cuadro
                    continue
                # Sin cámara y sin video de respaldo: tras unos segundos se avisa "error"
                if fallback is None:
                    if time.monotonic() - ultimo_ok > 5:
                        yield None, "error"
                        time.sleep(0.5)
                    else:
                        time.sleep(0.05)
                    continue
                # Sin imagen de la cámara: se lee el video preparado, a su velocidad real
                espera = proximo_respaldo - time.monotonic()
                if espera > 0:
                    time.sleep(espera)
                proximo_respaldo += pausa_respaldo
                if proximo_respaldo < time.monotonic() - 0.1:
                    proximo_respaldo = time.monotonic()   # muy atrasado: no se "corre" para alcanzar
                ret, frame = fallback.read()
                # Aqui se reinicia el video cuando termina
                if not ret:
                    fallback.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = fallback.read()
                if ret and frame is not None:
                    yield frame, "fallback"
                # Si todo falla esperamos un poco
                else:
                    time.sleep(0.05)
        finally:
            if fallback is not None:
                fallback.release()
                print("[INFO] Video de respaldo liberado")

class MotorDeteccion:
    def __init__(self, url, video_respaldo, umbral=0.70,duracion_votacion=5, espera_siguiente_votacion=10, min_votos=5):
        self.url = url
        self.video_respaldo = video_respaldo
        self.umbral = umbral
        # Votación: durante `duracion_votacion` segundos se cuentan las detecciones
        # de cada especie y gana la que más veces apareció.
        self.duracion_votacion = duracion_votacion
        self.espera_siguiente_votacion = espera_siguiente_votacion
        # Para confirmar un ave debe aparecer en al menos `min_votos` detecciones
        # dentro de la ventana; si no, se descarta y se vuelve a empezar.
        self.min_votos = min_votos

        # Avistamientos confirmados (los consume la interfaz).
        self.eventos = queue.Queue()

        self._lock = threading.Lock()
        self._nuevo = threading.Condition(self._lock)   # avisa cuando llega un cuadro nuevo
        self._n_frame = 0                               # sube con cada cuadro nuevo
        self._frame = None
        self._estado = "idle"
        self._stop = threading.Event()
        self._hilo = None

        self.model = None
        self._modelo_intentado = False

        self._reiniciar_votacion()

    # ---------- control ----------
    visible = False    # True solo mientras la ventana de la cámara en vivo está abierta
    tam_vista = None   # (ancho, alto) del recuadro de video en la interfaz
    _vista = None      # último cuadro ya listo para mostrar (RGB y del tamaño del recuadro)
    _n_vista = 0       # contador: la interfaz solo repinta cuando cambia
    _half = False      # media precisión (solo con tarjeta gráfica NVIDIA)

    def iniciar(self):
        if self._hilo is not None and self._hilo.is_alive():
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

    def configurar(self, url=None, umbral=None, espera=None):
        """Cambia parámetros en caliente (los usa el panel de administrador)."""
        if umbral is not None:
            self.umbral = umbral
        if espera is not None:
            self.espera_siguiente_votacion = espera
        if url is not None and url != self.url:
            self.url = url
            self.reiniciar()

    def obtener_estado(self):
        """Último fotograma (BGR) y su origen: connected | fallback | error | idle."""
        with self._lock:
            return self._frame, self._estado

    def esperar_frame(self, n_anterior, timeout=1.0):
        """Espera (hasta `timeout` s) un cuadro distinto del `n_anterior`.
        Devuelve (frame BGR, estado, número del cuadro). Lo usa la transmisión para
        mandar cada cuadro apenas llega, sin sondear con pausas fijas."""
        with self._lock:
            if self._n_frame == n_anterior:
                self._nuevo.wait(timeout)
            return self._frame, self._estado, self._n_frame

    def obtener_vista(self):
        """Cuadro listo para pintar (RGB, ya escalado a `tam_vista`), su origen y un contador
        que solo aumenta cuando hay un cuadro nuevo."""
        with self._lock:
            return self._vista, self._estado, self._n_vista

    def _preparar_vista(self, frame):
        """Escala y convierte a RGB aquí, en el hilo del motor: OpenCV libera el GIL,
        así la interfaz no gasta tiempo en esto y se mantiene fluida."""
        tam = self.tam_vista
        if not self.visible or not tam or frame is None:
            return None
        ancho, alto = tam
        fh, fw = frame.shape[:2]
        escala = min(ancho / fw, alto / fh)          # se mantiene la proporción
        destino = (max(1, int(fw * escala)), max(1, int(fh * escala)))
        interp = cv2.INTER_AREA if escala < 1 else cv2.INTER_LINEAR
        return cv2.cvtColor(cv2.resize(frame, destino, interpolation=interp), cv2.COLOR_BGR2RGB)

    # ---------- votación ----------
    def _reiniciar_votacion(self):
        self.inicio_votacion = time.monotonic()
        self.votos = {}
        self.mejor = {}
        self.espera_votacion = False
        self.fin_espera = 0.0

    # ---------- modelo ----------
    def _cargar_modelo(self):
        if self._modelo_intentado:
            return
        self._modelo_intentado = True
        ruta = os.path.join(BASE_DIR, "best.pt")
        if YOLO is None or sv is None:
            print("[AVISO] Falta ultralytics o supervision: se muestra el video sin detección.")
            return
        if not os.path.isfile(ruta):
            print(f"[AVISO] No se encontró el modelo {ruta}: se muestra el video sin detección.")
            return
        try:
            self.model = YOLO(ruta)
            print("[INFO] Clases del modelo:", self.model.names)
        except Exception as error:
            print(f"[ERROR] No se pudo cargar el modelo: {error}")
            return
        # Con tarjeta gráfica NVIDIA (PyTorch con CUDA) YOLO corre en la GPU y deja libre el
        # procesador para la interfaz. Sin GPU, se limita a la mitad de los núcleos para que
        # la interfaz siempre tenga procesador disponible.
        try:
            import torch
            if torch.cuda.is_available():
                self._half = True
                print(f"[INFO] Detección en GPU: {torch.cuda.get_device_name(0)}")
            else:
                torch.set_num_threads(max(2, (os.cpu_count() or 4) // 2))
                print(f"[INFO] Detección en CPU ({torch.get_num_threads()} hilos)")
        except Exception as error:
            print(f"[AVISO] No se pudo configurar PyTorch: {error}")

    # ---------- hilo principal ----------
    def _trabajo(self, stop):
        """Hilo del VIDEO: publica cada cuadro apenas llega (al ritmo de la cámara o del
        video de respaldo). YOLO corre en otro hilo, así una detección lenta ya no frena
        ni entrecorta lo que se transmite."""
        self._cargar_modelo()
        if self.model is not None:
            threading.Thread(target=self._bucle_deteccion, args=(stop,), daemon=True).start()
        try:
            fuente = FuenteCamara(self.url, self.video_respaldo)
            for frame, estado in fuente.iterar_frames(stop):
                if stop.is_set():
                    break
                vista = self._preparar_vista(frame)
                with self._lock:
                    self._frame = frame
                    self._estado = estado
                    if frame is not None:
                        self._n_frame += 1
                    if vista is not None:
                        self._vista = vista
                        self._n_vista += 1
                    elif frame is None:
                        self._vista = None      # la ventana en vivo muestra el aviso de error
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

    def _bucle_deteccion(self, stop):
        """Hilo de YOLO: analiza siempre el cuadro MÁS RECIENTE. Si YOLO es más lento que
        el video, simplemente se salta cuadros (cuenta menos votos), pero el video sigue fluido.
        Con alguien mirando analiza hasta ~30 veces por segundo; si nadie mira, unas 4."""
        visto = 0
        while not stop.is_set():
            with self._lock:
                if self._n_frame == visto:
                    self._nuevo.wait(0.5)
                frame, n = self._frame, self._n_frame
            if frame is None or n == visto:
                continue
            visto = n
            inicio = time.monotonic()
            try:
                self._detectar(frame)           # solo cuenta votos: el video no se modifica
            except Exception as error:
                print(f"[ERROR] Durante la detección: {error}")
            objetivo = 0.033 if self.visible else 0.25
            pausa = objetivo - (time.monotonic() - inicio)
            if pausa > 0:
                stop.wait(pausa)

    def _detectar(self, frame):
        """Corre YOLO sobre el cuadro y suma los votos de cada especie detectada.
        Al visitante se le muestra el video limpio: sin recuadros ni nombres."""
        ahora = time.monotonic()
        if self._half:
            try:   # media precisión en la GPU: más rápido y da las mismas detecciones
                resultado = self.model(frame, verbose=False, quantize=16)[0]
            except Exception:   # versiones antiguas de ultralytics no tienen `quantize`
                self._half = False
                resultado = self.model(frame, verbose=False)[0]
        else:
            resultado = self.model(frame, verbose=False)[0]
        detecciones = sv.Detections.from_ultralytics(resultado)
        # Descartar las detecciones bajo el umbral de confianza
        if detecciones.confidence is not None:
            detecciones = detecciones[detecciones.confidence > self.umbral]

        # Cada detección es un voto para su especie (con su recorte para la foto)
        if detecciones.class_id is not None and detecciones.confidence is not None:
            for class_id, confianza, caja in zip(
                    detecciones.class_id, detecciones.confidence, detecciones.xyxy):
                clase = str(self.model.names[int(class_id)])
                self._votar(clase, float(confianza), caja, frame, ahora)
        self._cerrar_votacion_si_corresponde(ahora)

    def _votar(self, clase, confianza, caja, frame, ahora):
        # Mientras dura la pausa entre avistamientos no se cuentan votos.
        if self.espera_votacion:
            if ahora < self.fin_espera:
                return
            self.espera_votacion = False
            self.inicio_votacion = ahora
            self.votos.clear()
            self.mejor.clear()
        self.votos[clase] = self.votos.get(clase, 0) + 1
        # Conservamos la mejor foto (mayor confianza) de cada especie.
        actual = self.mejor.get(clase)
        if actual is None or confianza > actual["confianza"]:
            self.mejor[clase] = {
                "imagen": self._recortar(frame, caja),
                "confianza": confianza,
            }

    def _cerrar_votacion_si_corresponde(self, ahora):
        if self.espera_votacion or ahora - self.inicio_votacion < self.duracion_votacion:
            return
        if not self.votos:
            # No hubo detecciones: abrimos otra ventana de votación.
            self.inicio_votacion = ahora
            return
        ganadora = max(self.votos, key=self.votos.get)
        if self.votos[ganadora] < self.min_votos:
            print(f"[VOTACIÓN] {ganadora}: {self.votos[ganadora]} votos (mínimo {self.min_votos}), se descarta")
            self.votos.clear()
            self.mejor.clear()
            self.inicio_votacion = ahora
            return
        datos = self.mejor[ganadora]
        print(f"[VOTACIÓN] Ganadora: {ganadora} ({self.votos[ganadora]} votos)")
        # Guardar y registrar en un hilo aparte para no frenar el video.
        threading.Thread(
            target=self._guardar_avistamiento,
            args=(ganadora, datos["imagen"], datos["confianza"]),
            daemon=True
        ).start()
        # Pausa antes de la siguiente votación.
        self.espera_votacion = True
        self.fin_espera = ahora + self.espera_siguiente_votacion

    def _guardar_avistamiento(self, clase, imagen, confianza):
        # Obtenemos la clase del ave
        id_ave = CLASES_AVE.get(clase)
        # Verificamos si hay
        if id_ave is None:
            print(f"[AVISO] Clase no registrada: {clase}")
            return
        # Guardamos el nombre de la captura con los datos del momento
        ruta = guardar_captura(nombre_ave=clase, frame=imagen)
        # La foto también va dentro de la base: así otro PC (el kiosco) la puede mostrar
        registrar_avistamiento(nombre_ave=clase, confianza=confianza, urlimagen=ruta, foto=foto_a_bytes(imagen))
        self.eventos.put({
            "clase": clase,
            "id_ave": id_ave,
            "ruta": ruta,
            "imagen": imagen,
            "momento": datetime.datetime.now(),
        })

    @staticmethod
    def _recortar(frame, caja, margen=0.5, ratio=4 / 3):
        """Recorta el ave con margen, en proporción 4:3, para que la foto se vea bien."""
        alto, ancho = frame.shape[:2]
        x1, y1, x2, y2 = [float(v) for v in caja]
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
