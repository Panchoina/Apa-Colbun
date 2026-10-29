import cv2
import threading
import time


class Camara:
    def __init__(
        self,
        url,
        video_respaldo,
        intervalo_reconexion=3,
        timeout_conexion=2000,
        timeout_lectura=2000,
        antiguedad_maxima=2.5
    ):
        self.url = url
        self.video_respaldo = video_respaldo
        self.intervalo_reconexion = intervalo_reconexion
        self.timeout_conexion = timeout_conexion
        self.timeout_lectura = timeout_lectura
        self.antiguedad_maxima = antiguedad_maxima

        # Estado compartido entre el hilo de cámara y el consumidor.
        self._lock = threading.Lock()
        self._ultimo_frame = None
        self._ultimo_frame_tiempo = 0.0

    def _leer_camara_ip(self, stop_event):
        """
        Hilo independiente: conecta con la cámara IP y actualiza
        el último fotograma disponible.
        """

        while not stop_event.is_set():

            if not self.url:
                return

            cap = None

            try:
                # Limitar las esperas de apertura y lectura de FFmpeg.
                parametros = [
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                    self.timeout_conexion,
                    cv2.CAP_PROP_READ_TIMEOUT_MSEC,
                    self.timeout_lectura,
                ]

                cap = cv2.VideoCapture(
                    self.url,
                    cv2.CAP_FFMPEG,
                    parametros
                )

                if not cap.isOpened():
                    print("[AVISO] No se pudo conectar con la cámara IP")
                    continue

                print("[OK] Cámara IP conectada")

                while not stop_event.is_set():
                    ret, frame = cap.read()

                    if not ret or frame is None:
                        print("[AVISO] Se perdió la conexión con la cámara")
                        break

                    # Publicar el fotograma más reciente.
                    with self._lock:
                        self._ultimo_frame = frame
                        self._ultimo_frame_tiempo = time.monotonic()

            except (cv2.error, TypeError, ValueError) as error:
                print(f"[AVISO] Error de cámara IP: {error}")

            except Exception as error:
                print(f"[AVISO] Error inesperado de cámara: {error}")

            finally:
                if cap is not None:
                    cap.release()

            # Esperar antes de volver a intentar la conexión.
            # Se puede interrumpir inmediatamente al detener el video.
            if not stop_event.is_set():
                stop_event.wait(self.intervalo_reconexion)

        print("[INFO] Hilo de cámara IP finalizado")

    def iterar_frames(self, stop_event):
        """
        Produce fotogramas para YOLO.

        connected: fotograma reciente de la cámara IP.
        fallback: fotograma del video de respaldo.
        """

        fallback = cv2.VideoCapture(self.video_respaldo)

        if not fallback.isOpened():
            fallback.release()
            raise RuntimeError(
                f"No se pudo abrir el video de respaldo: "
                f"{self.video_respaldo}"
            )

        hilo_camara = threading.Thread(
            target=self._leer_camara_ip,
            args=(stop_event,),
            daemon=True
        )

        hilo_camara.start()

        try:
            while not stop_event.is_set():

                frame_camara = None
                tiempo_frame = 0.0

                with self._lock:
                    if self._ultimo_frame is not None:
                        frame_camara = self._ultimo_frame.copy()
                        tiempo_frame = self._ultimo_frame_tiempo

                # Usar la cámara solo si el fotograma es reciente.
                if (
                    frame_camara is not None
                    and time.monotonic() - tiempo_frame
                    <= self.antiguedad_maxima
                ):
                    yield frame_camara, "connected"
                    continue

                # Si no hay una cámara disponible, leer el respaldo.
                ret, frame = fallback.read()

                if not ret:
                    # Reiniciar el video al llegar al final.
                    fallback.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = fallback.read()

                if ret and frame is not None:
                    yield frame, "fallback"
                else:
                    # Evitar consumir CPU si el video no entrega frames.
                    time.sleep(0.05)

        finally:
            fallback.release()
            print("[INFO] Video de respaldo liberado")
