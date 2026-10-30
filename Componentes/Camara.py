import os
import cv2
import time
import threading
import datetime
import tkinter as tk
import ttkbootstrap as ttk
import supervision as sv
# Imports para mostrar las imagenes
from PIL import Image, ImageTk, ImageOps
from ultralytics import YOLO
from ttkbootstrap.constants import *

# Consultas para guardar el avistamiento a la DB
from Negocio.Historial import (registrar_avistamiento, guardar_captura)
# Consultas que trae la informacion del historial
from Negocio.Historial import obtener_ultimo_avistamiento
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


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
                    # Declaramos la cantidad de tiempo de espera maxima si la cámara esta apagada
                    cv2.CAP_PROP_OPEN_TIMEOUT_MSEC,
                    self.timeout_conexion,
                    # Declaramos la cantidad de tiempo de espera maxima si la cámara si se desconecta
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
                        # Guardamos en ret si la lectura fue exitosa y frame la imagen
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
            # Si no stopeamos la cámara por nuestra decision intentamos reconectarla
            if not stop_event.is_set():
                stop_event.wait(self.intervalo_reconexion)
        print("[INFO] Hilo de cámara IP finalizado")
    # VERIFICAR QUE MEDIO AUDIOVISUAL SE USARA (CÁMARA O VIDEO DE RESPALDO)
    def iterar_frames(self, stop_event):
        # Abrimos el video de respaldo y lo dejamos en una variable
        fallback = cv2.VideoCapture(self.video_respaldo)
        # Comprobamos que funcione
        if not fallback.isOpened():
            fallback.release()
            raise RuntimeError(
                f"No se pudo abrir el video de respaldo: {self.video_respaldo}"
            )
        # Creamos un hilo que correra leer_camara_ip
        hilo_camara = threading.Thread(
            target=self._leer_camara_ip,
            args=(stop_event,),
            daemon=True
        )
        hilo_camara.start()

        try:
            while not stop_event.is_set():
                # Preparamos las variables
                frame_camara = None
                tiempo_frame = 0.0
                # Obtenemos el ultimo fotograma de la cámara
                with self._lock:
                    # Comprobamos si existe un fotograma recibido desde la cámara
                    if self._ultimo_frame is not None:
                        # hacemos una copia del ultimo fotograma
                        frame_camara = self._ultimo_frame.copy()
                        # recuperamos cuando se registro
                        tiempo_frame = self._ultimo_frame_tiempo
                # Verificamos si podemos seguir usando la cámara mediante si hay un frame disponible y calculando el tiempo transcurrido desde que se recibio el ultimo frame
                if (frame_camara is not None and time.monotonic() - tiempo_frame <= self.antiguedad_maxima):
                    # Entregamos el frame
                    yield frame_camara, "connected"
                    continue
                # Cuando la cámara no tiene una imagen disponible, se leera de los del video preparado
                ret, frame = fallback.read()
                # Aqui se reinicia el video cuando termina
                if not ret: 
                    fallback.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ret, frame = fallback.read()
                # Entregamos el frame que se recupero en el video de respaldo
                if ret and frame is not None:
                    yield frame, "fallback"
                # Si todo falla esperamos un poco
                else:
                    time.sleep(0.05)
        # Liberamos la variable del video de respaldo
        finally:
            fallback.release()
            print("[INFO] Video de respaldo liberado")
class VentanaCamara:
    # Traemos las variables de Interfaz.py
    def __init__(self, parent, url, video_respaldo, umbral=0.70, intervalo_registro=5):
        self.parent = parent
        self.url = url
        self.video_respaldo = video_respaldo
        self.umbral = umbral
        self.intervalo_registro = intervalo_registro
        # Estado de la ventana y del procesamiento.
        self.en_vivo = False
        self._job = None
        self._video_thread = None
        self._video_stop = threading.Event()

        self._frame_lock = threading.Lock()
        self._frame_anotado = None
        self._estado_video = "idle"

        self._ultimo_registro = {}
        self._ultimas_detecciones = []
        # Configuración de votación.
        self.duracion_votacion = 5
        self.espera_siguiente_votacion = 10
        # Estado de la votación.
        self.inicio_votacion = time.monotonic()
        self.votos = {}
        self.mejor_frame = {}
        self.espera_votacion = False
        self.fin_espera = 0
        # Cargar el modelo YOLO.
        ruta_modelo = os.path.join(BASE_DIR, "../best.pt")
        self.model = YOLO(ruta_modelo)
        print("[INFO] Clases del modelo:", self.model.names)

        self.box_annotator = sv.RoundBoxAnnotator()
        self.label_annotator = sv.LabelAnnotator()
        # Crear ventana independiente.
        self.ventana = ttk.Toplevel(parent)
        self.ventana.title("Cámara en vivo - Sistema de reconocimiento")
        self.ventana.geometry("1100x700")
        self.ventana.minsize(800, 500)

        self.construir_interfaz()

        self.ventana.protocol("WM_DELETE_WINDOW", self.cerrar)
    # AQUI DEFINIMOS LOS ESTILOS DE LA INTERFAZ O COMO SE VE
    def construir_interfaz(self):
        # configuramos el tamaño de la interfaz 
        self.ventana.columnconfigure(0, weight=3)
        self.ventana.columnconfigure(1, weight=1)
        self.ventana.rowconfigure(0, weight=1)

        # Panel de video.
        panel_video = tk.Frame(self.ventana, bg="#0B0F14")
        panel_video.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        self.lbl_cam = tk.Label(panel_video, bg="#0B0F14", fg="#C5CDD8", text="Cámara en espera", font=("Segoe UI", 12))
        self.lbl_cam.pack(fill=BOTH, expand=YES)

        self.lbl_estado = tk.Label(panel_video, text="Detección detenida", bg="#0B0F14", fg="#C5CDD8", font=("Segoe UI", 10))
        self.lbl_estado.pack(fill=X)

        self.btn_vivo = ttk.Button(panel_video, text="Iniciar detección", bootstyle="success", command=self.alternar_vivo)
        self.btn_vivo.pack(pady=12)

        # Panel de historial.
        panel_detecciones = ttk.Frame(self.ventana, padding=12)
        panel_detecciones.grid(row=0, column=1, sticky="nsew", padx=(0, 10), pady=10)
        ttk.Label(panel_detecciones, text="Último avistamiento", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 10))

        # Área desplazable.
        contenedor = ttk.Frame(panel_detecciones)
        contenedor.pack(fill=BOTH, expand=YES)
        contenedor.columnconfigure(0, weight=1)
        contenedor.rowconfigure(0, weight=1)

        self.canvas_historial = tk.Canvas(contenedor, highlightthickness=0)
        # SCROLL BAR
        scrollbar = ttk.Scrollbar(contenedor, orient=VERTICAL, command=self.canvas_historial.yview)
        self.canvas_historial.configure( yscrollcommand=scrollbar.set)
        self.canvas_historial.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.frame_historial = ttk.Frame(self.canvas_historial)
        self.id_frame_historial = self.canvas_historial.create_window((0, 0), window=self.frame_historial, anchor="nw")
        
        self.frame_historial.bind("<Configure>", lambda e: self.canvas_historial.configure(scrollregion=self.canvas_historial.bbox("all")))
        self.canvas_historial.bind("<Configure>",lambda e: self.canvas_historial.itemconfigure(self.id_frame_historial,width=e.width))

        # Referencias de imágenes para evitar que desaparezcan.
        self.imagenes_historial = []

        # Control de actualización.
        self.ultima_actualizacion_historial = 0

        # Cargar historial inicial.
        self.actualizar_historial(force=True)
    # ALTERNAR PARA QUE ESTE EN VIVO
    def alternar_vivo(self):
        # Comprobamos si esta en vivo
        if self.en_vivo:
            # Si lo esta lo tenemos (esto si le dimos denuevo al boton de en vivo)
            self.detener_vivo()
            return
        # Creamos un hilo para detener el video
        self._video_stop = threading.Event()
        # Activamos la camara
        self.en_vivo = True
        # Creamos otro hilo para 
        self._video_thread = threading.Thread(
            # Corremos la funcion worker
            target=self._worker_video,
            # Le enviamos la detencion
            args=(self._video_stop,),
            # Con esto el hilo terminara si se cierra el programa
            daemon=True
        )
        # Iniciamos el hilo
        self._video_thread.start()
        # Actualizamos la interfaz
        self.refrescar_vivo()
    # DETENER POR COMPLETO LA TRANSMISION
    def detener_vivo(self):
        # Cambiamos el estado de la cámara
        self.en_vivo = False
        # Le enviamos una "señal" al hilo para que worker se detenga
        self._video_stop.set()
        # Verificamos si hay una actualizacion programada
        if self._job:
            # La cancelamos
            self.ventana.after_cancel(self._job)
            # limpiamos la variable de las tareas pendientes
            self._job = None
        # Verificamos si hay fotogramas
        with self._frame_lock:
            # Limpiamos el ultimo fotograma que quedo guardado
            self._frame_anotado = None
            # Cambiamos a idle que significa que el video esta en espera
            self._estado_video = "idle"
        # TITULOS Y BOTONES
        self.lbl_cam.configure(image="", text="Cámara en espera")
        self.lbl_estado.configure(text="Detección detenida")
        self.btn_vivo.configure(text="Iniciar detección", bootstyle="success")
    # REFRESCAR LA CAMARA O EL VIDEO
    def refrescar_vivo(self):
        # Comprobamos si la ventana existe
        if not self.ventana.winfo_exists():
            # Si es que si existe no hacemos nada
            return
        # Utilizamos lock para que 2 hilos usen las mismas variables y de error
        with self._frame_lock:
            # Verificamos is el fotograma ya estaba procesado
            frame = (
                # si existe hacemos una copia del fotograma
                self._frame_anotado.copy()
                # Si es que no le asignamos none
                if self._frame_anotado is not None
                else None
            )
            # Recuperamos el estado de la cámara
            estado = self._estado_video
            # Creamos una copia de las listas de las ultimas detecciones
            detecciones = list(self._ultimas_detecciones)
        # Comprobamos si existe un fotograma
        if frame is not None:
            # Definimos el espacio minimo del video(Suena raro, pero max es para definir el minimo)
            ancho = max(320, self.lbl_cam.winfo_width())
            alto = max(240, self.lbl_cam.winfo_height())
            # Redimensionamos el fotograma
            frame = cv2.resize(frame, (ancho, alto))
            # Le damos color
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            # Se la pasamos a ttk
            self.photo_vivo = ImageTk.PhotoImage(Image.fromarray(rgb))
            self.lbl_cam.configure(image=self.photo_vivo, text="")
        # Si es que no pos no
        elif not self.en_vivo:
            self.lbl_cam.configure(image="", text="Cámara en espera")
        # LOS SIGUIENTES IF'S SON PARA VERIFICAR EL ESTADO DE LA CÁMARA
        if estado == "connected":
            texto = "Cámara IP conectada | YOLO activo"
            color = "#20A464"
        elif estado == "fallback":
            texto = "Cámara IP desconectada | Video de respaldo"
            color = "#D98E04"
        elif estado == "error":
            texto = "Error al procesar el video"
            color = "#E05252"
        else:
            texto = "Detección detenida"
            color = "#C5CDD8"
        # Titulo que muestra el estado de la cámara
        self.lbl_estado.configure(text=texto, fg=color)
        # Boton de iniciar deteccion
        self.btn_vivo.configure(text="Detener detección" if self.en_vivo else "Iniciar detección", bootstyle="danger" if self.en_vivo else "success")
        # Actualizar el historial
        self.actualizar_historial()
        # La siguiente actualizacion sera el 50 milisegundos
        self._job = self.ventana.after(50, self.refrescar_vivo)
    # ACTUALIZACION DEL HISTORIAL 
    def actualizar_historial(self, force=False):
        # Sacamos la hora actual
        ahora = time.monotonic()
        # Actualizar cada 2 segundos.
        if (
            not force
            and ahora - self.ultima_actualizacion_historial < 2
        ):
            return
        # Mandamos la hora a la que se actualizo
        self.ultima_actualizacion_historial = ahora
        # Consultar solamente el último avistamiento.
        registro = obtener_ultimo_avistamiento()
        # Limpiar la ficha anterior.
        for widget in self.frame_historial.winfo_children():
            widget.destroy()
        # Eliminamos las referencias de las fotos que estabamos mostrando
        self.imagenes_historial.clear()
        # Existen avistamientos?
        if not registro:
            # Si es que no mandamos un titulo que dice que no
            ttk.Label(self.frame_historial, text="Todavía no hay avistamientos.", font=("Segoe UI", 10)).pack(pady=20)
            return
        # Extraemos los datos
        (
            nombre,
            nombre_cientifico,
            descripcion,
            estado_conservacion,
            confianza,
            ruta_imagen,
            anio,
            mes,
            dia,
            hora,
            minuto,
            segundo
        ) = registro
        # Unimos la fecha
        fecha = f"{dia:02d}/{mes:02d}/{anio}"
        hora_registro = f"{hora:02d}:{minuto:02d}:{segundo:02d}"

        # Tarjeta principal estilo Pokédex.
        tarjeta = ttk.Frame(self.frame_historial, padding=12, bootstyle="secondary")
        tarjeta.pack(fill=X, pady=5)

        # Comprobamos si hay una imagen
        if ruta_imagen:
            # guardamos en una variable la ruta base
            carpeta_proyecto = os.path.dirname(BASE_DIR)
            # guardamos la ruta completa de donde esta la imagen 
            # POSIBLES CAMBIOS: GUARDE LA URL COMPLETA EN LA DB SIN QUERER
            ruta_completa = os.path.join(
                carpeta_proyecto,
                ruta_imagen
            )
            # Comprobamos si la imagen existe
            if os.path.isfile(ruta_completa):
                # Intentamos abrir la imagen
                try:
                    imagen = Image.open(ruta_completa).convert("RGB")
                    imagen = ImageOps.fit(imagen, (230, 170))
                    # Le enviamos la foto a ttk
                    foto = ImageTk.PhotoImage(imagen)
                    self.imagenes_historial.append(foto)
                    ttk.Label(tarjeta, image=foto).pack(pady=(0, 10))
                except Exception as error:
                    print(f"[AVISO] No se pudo cargar imagen: {error}")

        # Nombre común.
        ttk.Label(tarjeta, text=nombre, font=("Segoe UI", 16, "bold"), wraplength=230).pack(anchor="center", pady=(5, 0))
        # Nombre científico.
        ttk.Label(tarjeta, text=nombre_cientifico or "Sin información científica", font=("Segoe UI", 10, "italic"), wraplength=230).pack(anchor="center", pady=(2, 10))
        ttk.Separator(tarjeta).pack(fill=X, pady=8)
        # Confianza.
        ttk.Label(tarjeta, text=f"Confianza: {float(confianza):.2f}%", font=("Segoe UI", 11, "bold"), bootstyle="success").pack(anchor="w", pady=4)
        # Fecha y hora.
        ttk.Label(tarjeta, text=f"Fecha: {fecha}", font=("Segoe UI", 10)).pack(anchor="w", pady=3)
        ttk.Label(tarjeta, text=f"Hora: {hora_registro}", font=("Segoe UI", 10)).pack(anchor="w", pady=3)
        # Estado de conservación.
        ttk.Label(tarjeta, text=f"Estado: {estado_conservacion or 'Sin información'}", font=("Segoe UI", 10), wraplength=230).pack(anchor="w", pady=3)
        # Descripción.
        ttk.Label(tarjeta, text="Descripción", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(10, 3))
        ttk.Label(tarjeta, text=descripcion or "Sin descripción disponible.", font=("Segoe UI", 9), wraplength=230, justify=LEFT).pack(anchor="w")

        self.canvas_historial.yview_moveto(0)
    # PROCESAMIENTO DE LA CÁMARA/VIDEO + VOTACIÓN + MITIGACION
    def _worker_video(self, stop):
        try:
            # Creamos una variable que tenga la fuente de la cámara y el video de respaldo
            camara = FuenteCamara(
                url=self.url,
                video_respaldo=self.video_respaldo
            )
            # Frame es la imagen actual que tenemos de la cámara o del video de respaldo y estado indica de donde proviene el frame
            for frame, estado in camara.iterar_frames(stop):
                # Aqui hacemos el reconocimiento, aqui entrega el resultado del reconocimiento
                resultado = self.model(frame, verbose=False)[0]
                # Pasamos los resultados a supervision
                detecciones = sv.Detections.from_ultralytics(resultado)
                # Esto es un filtro para descartar las detecciones fuera del umbral
                if detecciones.confidence is not None:
                    detecciones = detecciones[
                        detecciones.confidence > self.umbral
                    ]
                # Listas
                etiquetas = []
                detecciones_actuales = []
                # Verificamos si tenemos los datos que necesitamos
                if (detecciones.class_id is not None and detecciones.confidence is not None):
                    # Utilizamos zip para recorrer 2 colecciones simultaneamente
                    for class_id, confianza in zip(
                        detecciones.class_id,
                        detecciones.confidence
                    ):
                        # Obtenemos el nombre de la especie
                        nombre = self.model.names[int(class_id)]
                        # Lo juntamos
                        etiquetas.append(f"{nombre} {confianza:.2f}")
                        # Obtenemos la hora actual
                        ahora = time.monotonic()
                        # VOTACION VOTACION VOTACION
                        # Comprobar si estamos en periodo de espera.
                        if self.espera_votacion:
                            if ahora < self.fin_espera:
                                continue
                            # Iniciar nueva votación.
                            self.espera_votacion = False
                            self.inicio_votacion = ahora
                            # Eliminamos los votos anteriores
                            self.votos.clear()
                            # Eliminamos las fotos anteriores
                            self.mejor_frame.clear()
                        # Registrar voto de la especie detectada.
                        if nombre not in self.votos:
                            self.votos[nombre] = 0
                            self.mejor_frame[nombre] = {
                                "frame": frame.copy(),
                                "confianza": float(confianza)
                            }
                            # Agregamos 1 punto para la clase
                        self.votos[nombre] += 1
                        # Conservar el fotograma o foto que se haya registrado con mayor confianza.
                        if float(confianza) > self.mejor_frame[nombre]["confianza"]:
                            self.mejor_frame[nombre] = {
                                "frame": frame.copy(),
                                "confianza": float(confianza)
                            }
                    # Comprobar si terminó el periodo de votación.
                    if (not self.espera_votacion and ahora - self.inicio_votacion >= self.duracion_votacion):
                        if self.votos:
                            # Identificar la especie con más votos.
                            especie_ganadora = max(self.votos, key=self.votos.get)
                            cantidad_votos = self.votos[especie_ganadora]
                            # Guardamos en una variable la especie ganadora
                            datos = self.mejor_frame[especie_ganadora]
                            print(f"[VOTACIÓN] Ganadora: {especie_ganadora} " f"({cantidad_votos} votos)")
                            # Guardar fotografía.
                            ruta_imagen = guardar_captura(nombre_ave=especie_ganadora, frame=datos["frame"])
                            # Registrar en PostgreSQL.
                            id_historial = registrar_avistamiento(nombre_ave=especie_ganadora, confianza=datos["confianza"], urlimagen=ruta_imagen)
                            # Comprobamos si se guardo en la DB
                            if id_historial is not None:
                                hora = datetime.datetime.now().strftime("%H:%M:%S")
                                detecciones_actuales.append((hora, especie_ganadora))
                            # Iniciar periodo de espera de 10 segundos.
                            self.espera_votacion = True
                            self.fin_espera = ahora + self.espera_siguiente_votacion
                        else:
                            # No hubo detecciones: iniciar otra ventana.
                            self.inicio_votacion = ahora
                # Recuadros que se ponen encima del objeto identificado
                # Cuadrado
                anotado = self.box_annotator.annotate(scene=frame.copy(), detections=detecciones)
                # Texto
                anotado = self.label_annotator.annotate(scene=anotado, detections=detecciones, labels=etiquetas)
                # Verificamos si tenemos que detener el proceso
                if stop.is_set():
                    break
                # Mandamos los datos a la interfaz grafica
                with self._frame_lock:
                    self._frame_anotado = anotado
                    self._estado_video = estado
                    self._ultimas_detecciones.extend(detecciones_actuales)
                    self._ultimas_detecciones = (self._ultimas_detecciones[-8:])

        except Exception as error:
            print(f"[ERROR] Durante la detección: {error}")
            with self._frame_lock:
                self._estado_video = "error"

    def cerrar(self):
        self.detener_vivo()
        self.ventana.destroy()