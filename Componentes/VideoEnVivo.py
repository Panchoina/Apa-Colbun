"""
VideoEnVivo.py — CLIENTE: video para la ventana "en vivo". SIN YOLO.

En el PC de la interfaz no se detecta nada (eso lo hace Detector.py en el servidor).
Este módulo muestra el video que TRANSMITE EL SERVIDOR (http://<servidor>:8090/video):
son exactamente las imágenes que está analizando YOLO, así el video y las tarjetas de
"nuevo avistamiento" siempre coinciden. El estado (EN VIVO / GRABADO) también se le
pregunta al servidor (http://<servidor>:8090/estado).

Si el servidor no responde, se muestra el Aves.mp4 de ESTE PC (solo para mirar, sin
detectar nada) y, apenas el servidor vuelve, se cambia solo a su video.
Los avistamientos llegan por la base de datos (Componentes/Receptor.py) y se dejan en
`motor.eventos`, igual que antes.

Para no cargar la cámara ni la red, el video solo se lee mientras la ventana
"en vivo" está abierta (cuando la interfaz pone `motor.visible = True`).

MotorVideo tiene los mismos métodos que el antiguo MotorDeteccion, así las Vistas
no cambian: eventos, visible, tam_vista, obtener_vista(), obtener_estado(),
configurar(), iniciar(), detener() y reiniciar().

Estados que entrega obtener_vista() / obtener_estado():
    connected   video del servidor, que está usando la cámara IP   (EN VIVO)
    fallback    video del servidor, que usa su Aves.mp4: falta la cámara
    local       Aves.mp4 de ESTE PC: falta el servidor (aquí no se detecta nada)
    error       no hay servidor ni video local
    idle        ventana cerrada / todavía conectando
"""
import json
import queue
import threading
import time
import urllib.request

import cv2


class FuenteCamara:
    # TRAEMOS LOS DATOS DE INTERFAZ.PY
    def __init__(self, url, video_respaldo, intervalo_reconexion=3, timeout_conexion=2000, timeout_lectura=2000, antiguedad_maxima=2.5, espera_inicial=3):
        # Guardamos todo en variables
        # espera_inicial: al abrir la ventana se espera ese tiempo al servidor antes de
        # mostrar el video local (así no aparece un instante el video equivocado).
        self.espera_inicial = espera_inicial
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
        # Video de respaldo PROPIO de este PC (Aves.mp4): solo se usa si el servidor no
        # responde. Si no está, tras unos segundos se avisa "error".
        fallback = cv2.VideoCapture(self.video_respaldo) if self.video_respaldo else None
        if fallback is not None and not fallback.isOpened():
            fallback.release()
            fallback = None
            print(f"[AVISO] No se pudo abrir el video de respaldo: {self.video_respaldo}")
        # Creamos un hilo que correra leer_camara_ip
        hilo_camara = threading.Thread(
            target=self._leer_camara_ip,
            args=(stop_event,),
            daemon=True
        )
        hilo_camara.start()
        inicio = ultimo_ok = time.monotonic()   # última vez que hubo imagen del servidor
        hubo_servidor = False
        usando_local = False

        try:
            while not stop_event.is_set():
                frame_camara = None
                tiempo_frame = 0.0
                # Obtenemos el ultimo fotograma de la cámara
                with self._lock:
                    if self._ultimo_frame is not None:
                        frame_camara = self._ultimo_frame.copy()
                        tiempo_frame = self._ultimo_frame_tiempo
                # ¿Podemos seguir usando la cámara? Hay frame y es reciente
                if (frame_camara is not None and time.monotonic() - tiempo_frame <= self.antiguedad_maxima):
                    ultimo_ok = time.monotonic()
                    hubo_servidor = True
                    if usando_local:
                        usando_local = False
                        print("[OK] Volvió el video del servidor")
                    yield frame_camara, "connected"
                    continue
                # Recién abierta la ventana: se le da tiempo al servidor para responder
                if not hubo_servidor and time.monotonic() - inicio < self.espera_inicial:
                    time.sleep(0.05)
                    continue
                # Sin cámara y sin video de respaldo: tras unos segundos se avisa "error"
                if fallback is None:
                    if time.monotonic() - ultimo_ok > 5:
                        yield None, "error"
                        time.sleep(0.5)
                    else:
                        time.sleep(0.05)
                    continue
                # Sin imagen del servidor: se muestra el video local (sin detección)
                if not usando_local:
                    usando_local = True
                    print("[AVISO] Sin video del servidor: se muestra el video local (sin detección)")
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


class MotorVideo:
    def __init__(self, url, video_respaldo, umbral=None, espera_siguiente_votacion=None):
        self.url = url
        self.video_respaldo = video_respaldo
        # Solo se guardan para el panel de administrador: la detección real se ajusta
        # en servidor/Config.py.
        self.umbral = umbral
        self.espera_siguiente_votacion = espera_siguiente_votacion

        # Avistamientos para la interfaz (los deja aquí Componentes/Receptor.py)
        self.eventos = queue.Queue()

        self._lock = threading.Lock()
        self._frame = None
        self._estado = "idle"
        self._vista = None
        self._n_vista = 0
        self._tam_vista = None
        self._visible = False
        self._activo = False                # iniciar() fue llamado y detener() todavía no
        self._stop = threading.Event()
        self._hilo = None
        self._estado_servidor = None        # lo que está usando el servidor (cámara o respaldo)

    # ---------- lo que usa la ventana en vivo ----------
    @property
    def visible(self):
        return self._visible

    @visible.setter
    def visible(self, valor):
        self._visible = bool(valor)
        if self._activo and self._visible:
            self._arrancar()
        elif not self._visible:
            self._parar()

    @property
    def tam_vista(self):
        return self._tam_vista

    @tam_vista.setter
    def tam_vista(self, valor):
        self._tam_vista = valor

    def obtener_estado(self):
        """Último fotograma (BGR) y su origen: connected | fallback | error | idle."""
        with self._lock:
            return self._frame, self._estado

    def obtener_vista(self):
        """Cuadro listo para pintar (RGB, ya escalado a `tam_vista`), su origen y un contador
        que solo aumenta cuando hay un cuadro nuevo."""
        with self._lock:
            return self._vista, self._estado, self._n_vista

    # ---------- control ----------
    def iniciar(self):
        self._activo = True
        if self._visible:
            self._arrancar()

    def detener(self):
        self._activo = False
        self._parar()

    def reiniciar(self):
        self._parar()
        if self._activo and self._visible:
            self._arrancar()

    def configurar(self, url=None, umbral=None, espera=None):
        """Panel de administrador. En el cliente solo la URL tiene efecto (cambia el video
        que se muestra aquí); umbral y espera se guardan pero no llegan al servidor."""
        if umbral is not None:
            self.umbral = umbral
        if espera is not None:
            self.espera_siguiente_votacion = espera
        if url is not None and url != self.url:
            self.url = url
            self.reiniciar()

    def _arrancar(self):
        if self._hilo is not None and self._hilo.is_alive() and not self._stop.is_set():
            return                          # ya está corriendo
        self._stop = threading.Event()
        self._hilo = threading.Thread(target=self._trabajo, args=(self._stop,), daemon=True)
        self._hilo.start()

    def _parar(self):
        self._stop.set()

    # ---------- hilo del video ----------
    def _preparar_vista(self, frame):
        """Escala y convierte a RGB aquí, en el hilo del video: así la interfaz no gasta
        tiempo en esto y se mantiene fluida."""
        tam = self._tam_vista
        if not tam or frame is None:
            return None
        ancho, alto = tam
        fh, fw = frame.shape[:2]
        escala = min(ancho / fw, alto / fh)          # se mantiene la proporción
        destino = (max(1, int(fw * escala)), max(1, int(fh * escala)))
        interp = cv2.INTER_AREA if escala < 1 else cv2.INTER_LINEAR
        return cv2.cvtColor(cv2.resize(frame, destino, interpolation=interp), cv2.COLOR_BGR2RGB)

    def _url_estado(self):
        """http://servidor:8090/video -> http://servidor:8090/estado (si la URL es la del
        servidor; con una cámara IP directa no hay estado que preguntar)."""
        url = str(self.url or "").rstrip("/")
        return url[:-len("/video")] + "/estado" if url.endswith("/video") else None

    def _vigilar_estado(self, stop):
        """Cada segundo pregunta al servidor si está mostrando la cámara o el video de
        respaldo, para que la píldora diga EN VIVO o GRABADO como corresponde."""
        url = self._url_estado()
        while url and not stop.is_set():
            try:
                with urllib.request.urlopen(url, timeout=2) as respuesta:
                    self._estado_servidor = json.loads(respuesta.read().decode()).get("estado")
            except Exception:
                self._estado_servidor = None    # no es el servidor o no responde
            stop.wait(1.0)

    def _trabajo(self, stop):
        self._estado_servidor = None
        threading.Thread(target=self._vigilar_estado, args=(stop,), daemon=True).start()
        try:
            fuente = FuenteCamara(self.url, self.video_respaldo)
            for frame, estado in fuente.iterar_frames(stop):
                inicio = time.monotonic()
                if stop.is_set():
                    break
                # Llegan imágenes del servidor: se muestra si él usa la cámara o el respaldo.
                # Si todavía no se sabe (o el servidor dejó de responder), se mantiene la
                # píldora anterior en vez de decir "EN VIVO" sin estar seguros.
                if estado == "connected" and self._url_estado():
                    if self._estado_servidor in ("connected", "fallback"):
                        estado = self._estado_servidor
                    else:
                        estado = self._estado
                elif estado == "fallback":
                    estado = "local"        # el video grabado es el de este PC, no el del servidor
                vista = self._preparar_vista(frame)
                with self._lock:
                    if self._stop is not stop:
                        break               # ya hay otro hilo de video más nuevo
                    self._frame = frame
                    self._estado = estado
                    if vista is not None:
                        self._vista = vista
                        self._n_vista += 1
                    elif frame is None:
                        self._vista = None  # la ventana en vivo muestra el aviso de error
                # Máximo ~30 cuadros por segundo (y no adelanta el video de respaldo)
                pausa = 0.033 - (time.monotonic() - inicio)
                if pausa > 0:
                    time.sleep(pausa)
        except Exception as error:
            print(f"[ERROR] Video en vivo: {error}")
            with self._lock:
                if self._stop is stop:
                    self._estado = "error"
        finally:
            with self._lock:
                if self._stop is stop and self._estado != "error":
                    self._frame = None
                    self._estado = "idle"
