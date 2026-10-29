import datetime
import os
import threading
import time
import tkinter as tk
from tkinter import filedialog

import cv2
import supervision as sv
import ttkbootstrap as ttk
from PIL import Image, ImageTk
from ttkbootstrap.constants import *
from ultralytics import YOLO
# Para los sonidos
import pygame
# Componente de la barra de reproduccion
from Componentes.Reproductor import Reproductor
import os
# Base de las carpetas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Imagenes
CARPETA_IMAGENES = os.path.join(BASE_DIR, "Style/Image")
# Sonidos
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")

# Inicializar el sistema de audio
try:
    pygame.mixer.init()
    print("[OK] Sistema de audio inicializado")
except pygame.error as e:
    print(f"[ERROR] No se pudo inicializar el audio: {e}")
try:                      # Narración opcional: pip install pyttsx3
    import pyttsx3
except ImportError:
    pyttsx3 = None

# ---------- Configuración de detección (valores iniciales) ----------
# URL de la cámara IP (ej. app IP Webcam en celular). Si no hay cámara activa, el sistema conmuta automáticamente al video de respaldo.
URL_CAMARA = "http://192.168.1.82:8080/video"
# Video que se reproduce cuando la cámara IP no está conectada
VIDEO_RESPALDO = "Video de gato.mp4"
INTERVALO_RECONEXION = 3
UMBRAL_CONFIANZA = 0.70
INTERVALO_REGISTRO = 5  # segundos por clase detectada

# Credenciales provisorias del panel de administrador.
# En producción: validar contra PostgreSQL con contraseña hasheada.
ADMIN_USER = "admin"
ADMIN_PASS = "admin"

FONT = "Segoe UI"

# ---------- Paletas ----------
PALETAS = {
    "normal": dict(theme="litera", BG="#F3F5F9", SURFACE="#FFFFFF", HOVER="#F7F9FF",
                   PLACEHOLDER="#EEF1F6", BORDER="#DDE2EA", ACCENT="#3B6FE0",
                   TEXT="#1F2933", MUTED="#5F6B7A"),
    "oscuro": dict(theme="darkly", BG="#0F1419", SURFACE="#1A212B", HOVER="#222B37",
                   PLACEHOLDER="#2A3441", BORDER="#303B49", ACCENT="#5B8CFF",
                   TEXT="#E6EAF0", MUTED="#9AA7B6"),
    "contraste": dict(theme="darkly", BG="#000000", SURFACE="#121212", HOVER="#1E1E1E",
                      PLACEHOLDER="#2A2A2A", BORDER="#FFFFFF", ACCENT="#FFD400",
                      TEXT="#FFFFFF", MUTED="#E0E0E0"),
}

# ---------- Textos (ES / EN) ----------
TEXTOS = {
    "es": dict(
        title="Panel de Aves", home="Inicio", history="Historial", sounds="Sonidos",
        live="Cámara en vivo", settings="Configuración",
        sub_inicio="Selecciona una especie para ver más detalles",
        sub_ave="Detalle de la especie", sub_historial="Aves avistadas",
        sub_sonidos="Escucha el canto de cada especie",
        sub_envivo="Detección automática de aves", sub_config="Configuración del sistema",
        sub_config_accesibilidad="Opciones de accesibilidad",
        sub_config_apariencia="Idioma y tema visual",
        sub_config_avanzada="Parámetros de detección",
        sub_admin_login="Acceso restringido", sub_admin_aves="Aves registradas",
        sub_admin_edit="Edición de datos de la especie",
        back="← Volver", listen="🔊 Leer en voz alta", play="▶ Reproducir sonido",
        register="＋ Registrar avistamiento", registered="Avistamiento registrado",
        desc="Descripción de la especie. Reemplazar con los datos del catálogo.",
        empty="Aún no hay avistamientos registrados.", clear="Limpiar historial",
        time="Hora", species="Especie", start="▶ Iniciar detección", stop="■ Detener",
        cam_idle="📷  Cámara en espera", last_det="Últimas detecciones",
        detected="Se detectó", sound_cap="canto distintivo de la especie",
        n_species="especies disponibles", n_records="registros",
        no_tts="Para narración instala: pip install pyttsx3",
        language="Idioma", text_size="Tamaño del texto", normal="Normal",
        large="Grande", xlarge="Muy grande", contrast="Modo alto contraste",
        narration="Narrar textos en voz alta", subtitles="Subtítulos descriptivos para sonidos",
        reset="Restablecer valores", bird="Ave", accessibility="Accesibilidad",
        appearance="Apariencia", advanced="Configuración Avanzada",
        admin_panel="Panel de Administrador", admin_title="Panel Administrador",
        user="Usuario", password="Contraseña", login="Ingresar",
        login_error="Usuario o contraseña incorrectos", theme="Tema",
        light="Claro", dark="Oscuro", conf="Umbral de confianza",
        cam_url="URL de la cámara", reg_interval="Intervalo de registro (segundos)",
        apply="Aplicar", applied="Configuración aplicada", editing="Editando",
        name="Nombre", description="Descripción", status="Estado", image="Imagen",
        audio="Audio", edit="Editar", save="Guardar cambios", saved="Cambios guardados",
        active="Activa", inactive="Inactiva", choose="Examinar…"),
    "en": dict(
        title="Bird Dashboard", home="Home", history="History", sounds="Sounds",
        live="Live camera", settings="Settings",
        sub_inicio="Select a species to see more details",
        sub_ave="Species details", sub_historial="Sighted birds",
        sub_sonidos="Listen to each species' call",
        sub_envivo="Automatic bird detection", sub_config="System settings",
        sub_config_accesibilidad="Accessibility options",
        sub_config_apariencia="Language and visual theme",
        sub_config_avanzada="Detection parameters",
        sub_admin_login="Restricted access", sub_admin_aves="Registered birds",
        sub_admin_edit="Edit species data",
        back="← Back", listen="🔊 Read aloud", play="▶ Play sound",
        register="＋ Log sighting", registered="Sighting logged",
        desc="Species description. Replace with catalogue data.",
        empty="No sightings logged yet.", clear="Clear history",
        time="Time", species="Species", start="▶ Start detection", stop="■ Stop",
        cam_idle="📷  Camera on standby", last_det="Latest detections",
        detected="Detected", sound_cap="distinctive call of the species",
        n_species="species available", n_records="records",
        no_tts="For narration install: pip install pyttsx3",
        language="Language", text_size="Text size", normal="Normal",
        large="Large", xlarge="Extra large", contrast="High contrast mode",
        narration="Read texts aloud", subtitles="Descriptive captions for sounds",
        reset="Reset to defaults", bird="Bird", accessibility="Accessibility",
        appearance="Appearance", advanced="Advanced Settings",
        admin_panel="Administrator Panel", admin_title="Administrator Panel",
        user="Username", password="Password", login="Log in",
        login_error="Incorrect username or password", theme="Theme",
        light="Light", dark="Dark", conf="Confidence threshold",
        cam_url="Camera URL", reg_interval="Logging interval (seconds)",
        apply="Apply", applied="Settings applied", editing="Editing",
        name="Name", description="Description", status="Status", image="Image",
        audio="Audio", edit="Edit", save="Save changes", saved="Changes saved",
        active="Active", inactive="Inactive", choose="Browse…"),
}

# Datos editables desde el panel de administrador.
# Nombre/descripcion vacíos = se usan los textos por defecto del idioma activo.
# Conexion con la DB
from Negocio.Database import obtener_conexion

def obtener_aves():
    # Consulta para traer los datos de las aves
    consulta = """
        SELECT
            a.id_ave,
            a.nombre,
            a.nombrecientifico,
            a.descripcion,
            a.estadoconservacion,
            a.urlimagen,
            a.urlsonido,
            f.nombrefamilia
        FROM ave AS a
        LEFT JOIN familia AS f
            ON a.id_familia = f.id_familia
        ORDER BY a.nombre;
    """
    # cuando se obtiene la conexion =
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            # Ejecutamos la consulta
            cursor.execute(consulta)
            # Guardamos las columnas
            columnas = [columna.name for columna in cursor.description]
            # Retornamos en un diccionario las columans con las filas
            return [
                dict(zip(columnas, fila))
                for fila in cursor.fetchall()
            ]
# creamos la ruta de las imagenes
def obtener_ruta_imagen(nombre_archivo):
    # si no hay imagen no retornamos nada
    if not nombre_archivo:
        return None
    # guardamos en una variable la ruta
    ruta = os.path.join(CARPETA_IMAGENES, nombre_archivo)
    # si existe devolvemos la ruta
    if os.path.isfile(ruta):
        return ruta
    # si no, pues no
    return None
# creamos la ruta de los audios
def obtener_ruta_sonido(nombre_archivo):
    ruta = os.path.join(CARPETA_SONIDOS, nombre_archivo)
    return ruta if os.path.isfile(ruta) else None

def cargar_catalogo():
    # Guardamos las aves en una variable
    registros = obtener_aves()
    # creamos un array para guardar las aves
    catalogo = []
    # en el for estamos recorriendo los datos de las aves
    for ave in registros:
        catalogo.append({
            "id": ave["id_ave"],
            "nombre": ave["nombre"],
            "nombrecientifico": ave["nombrecientifico"],
            "descripcion": ave["descripcion"] or "",
            "estadoconservacion": ave["estadoconservacion"] or "No especificado",
            "familia": ave["nombrefamilia"] or "Sin familia registrada",
            "estado": "activa",
            "imagen": ave["urlimagen"] or "",
            "audio": ave["urlsonido"] or ""
        })
    # retornamos catalogo
    return catalogo
# mandamos los datos a la interfaz
AVES = cargar_catalogo()

class PanelAves:
    def __init__(self):
        # Estado y preferencias
        self.lang, self.escala, self.tema = "es", 1.0, "claro"
        self.contraste = self.narrar = self.subtitulos = False
        self.vista, self.ave_actual, self.admin = "inicio", None, False
        self.historial = []            # [(hora, nombre_especie)]
        self.en_vivo, self._job = False, None
        self._hablando = self._aviso_tts = False
        self._tema = None
        self._barra_job = None
        self._imgs = {}
        self.url_camara, self.umbral = URL_CAMARA, UMBRAL_CONFIANZA
        self.intervalo_registro = INTERVALO_REGISTRO

        self.app = ttk.Window(themename="litera")
        self.app.minsize(820, 540)
        w, h = 1000, 680
        x = (self.app.winfo_screenwidth() - w) // 2
        y = (self.app.winfo_screenheight() - h) // 2
        self.app.geometry(f"{w}x{h}+{x}+{y}")

        # Variables de la configuración (persisten entre vistas)
        self.v_lang = tk.StringVar(value=self.lang)
        self.v_escala = tk.StringVar(value=str(self.escala))
        self.v_tema = tk.StringVar(value=self.tema)
        self.v_contraste = tk.BooleanVar(value=self.contraste)
        self.v_narrar = tk.BooleanVar(value=self.narrar)
        self.v_subs = tk.BooleanVar(value=self.subtitulos)
        self.v_umbral = tk.DoubleVar(value=self.umbral)
        self.v_url = tk.StringVar(value=self.url_camara)
        self.v_intervalo = tk.IntVar(value=self.intervalo_registro)

        self.barra_lbl = tk.Label(self.app, anchor="center", padx=12, pady=8)
        self.root = tk.Frame(self.app)
        self.root.pack(fill=BOTH, expand=YES)

        # ---------- Motor de detección ----------
        # Modelo cargado: 'yolo26n.pt' (descargado automáticamente) o 'yolov8n.pt'
        self.model = YOLO("best.pt")
        self.box_annotator = sv.RoundBoxAnnotator()
        self.label_annotator = sv.LabelAnnotator()

        # Comunicación segura entre el hilo de detección y la interfaz
        self._frame_lock = threading.Lock()
        self._frame_anotado = None
        self._estado_video = "idle"
        self._video_thread = None
        self._video_stop = threading.Event()
        self._ultimo_registro = {}

        self.aplicar_tema()
        self.construir()

    # ---------- utilidades ----------
    def t(self, clave):
        return TEXTOS[self.lang][clave]

    def f(self, size, bold=False):
        return (FONT, max(7, int(size * self.escala)), "bold" if bold else "normal")

    def nombre(self, ave):
        return ave["nombre"] or f"{self.t('bird')} {ave['id']}"

    def descripcion(self, ave):
        return ave["descripcion"] or self.t("desc")

    def imagen(self, ruta, w, h):
        # Traemos la ruta y vemos si es none
        if not ruta:
            return None

        # Si solo llega el nombre del archivo, obtener su ruta completa (En la base de datos tengo solo el nombre del archivo)
        if not os.path.isabs(ruta):
            ruta = obtener_ruta_imagen(ruta)

        if not ruta:
            return None
        # Guardamos la ruta, w que es el ancho y h que es el alto
        clave = (ruta, w, h)
        # abrimos la imagen con 
        if clave not in self._imgs:
            try:
                im = Image.open(ruta).convert("RGB")
                im.thumbnail((w, h))
                self._imgs[clave] = ImageTk.PhotoImage(im)
            except Exception as e:
                print(f"[ERROR] No se pudo cargar la imagen '{ruta}': {e}")
                self._imgs[clave] = None
        # mandamos la imagen
        return self._imgs[clave]
    def reproducir_sonido(self, ave):
        nombre_archivo = ave.get("audio")

        if not nombre_archivo:
            self.barra("Esta ave no tiene un sonido registrado.", 3000)
            return

        ruta = obtener_ruta_sonido(nombre_archivo)

        if not ruta:
            self.barra(f"No se encontró el sonido: {nombre_archivo}", 3000)
            return

        try:
            pygame.mixer.music.load(ruta)
            pygame.mixer.music.play()
        except Exception as e:
            print(f"[ERROR] No se pudo reproducir el sonido: {e}")
            self.barra("No se pudo reproducir el sonido.", 3000)

    def aplicar_tema(self):
        clave = "contraste" if self.contraste else ("oscuro" if self.tema == "oscuro" else "normal")
        p = self.p = PALETAS[clave]
        if self._tema != p["theme"]:
            self.app.style.theme_use(p["theme"])
            self._tema = p["theme"]
        s = self.app.style
        s.configure("Header.TFrame", background=p["SURFACE"])
        s.configure("Screen.TFrame", background=p["BG"])
        s.configure("TButton", font=self.f(10))
        s.configure("Treeview", font=self.f(10), rowheight=int(30 * self.escala))
        s.configure("Treeview.Heading", font=self.f(10, True))
        self.app.configure(bg=p["BG"])
        self.root.configure(bg=p["BG"])
        self.barra_lbl.configure(bg=p["ACCENT"], fg=p["BG"], font=self.f(11, True))

    def tooltip(self, widget, texto):
        tip = {"w": None}

        def show(_):
            if tip["w"]:
                return
            w = tk.Toplevel(widget)
            w.wm_overrideredirect(True)
            w.geometry(f"+{widget.winfo_rootx()}+{widget.winfo_rooty() + widget.winfo_height() + 4}")
            tk.Label(w, text=texto, bg=self.p["TEXT"], fg=self.p["SURFACE"],
                     font=self.f(9), padx=8, pady=4).pack()
            tip["w"] = w

        def hide(_):
            if tip["w"]:
                tip["w"].destroy()
                tip["w"] = None

        widget.bind("<Enter>", show, add="+")
        widget.bind("<Leave>", hide, add="+")
        widget.bind("<Button-1>", hide, add="+")

    def barra(self, texto, ms=3500):
        """Mensaje temporal en la parte inferior (avisos y subtítulos)."""
        self.barra_lbl.configure(text=texto)
        self.barra_lbl.pack(side=BOTTOM, fill=X, before=self.root)
        if self._barra_job:
            self.app.after_cancel(self._barra_job)
        self._barra_job = self.app.after(ms, self.barra_lbl.pack_forget)

    def hablar(self, texto, forzar=False):
        if not (self.narrar or forzar):
            return
        if pyttsx3 is None:
            if forzar or not self._aviso_tts:
                self._aviso_tts = True
                self.barra(self.t("no_tts"), 5000)
            return
        if self._hablando:
            return
        palabras = ("spanish", "español", "es_", "es-") if self.lang == "es" else ("english", "en_", "en-")

        def run():
            self._hablando = True
            try:
                motor = pyttsx3.init()
                for v in motor.getProperty("voices"):
                    if any(k in f"{v.id} {v.name}".lower() for k in palabras):
                        motor.setProperty("voice", v.id)
                        break
                motor.say(texto)
                motor.runAndWait()
            except Exception:
                pass
            finally:
                self._hablando = False

        threading.Thread(target=run, daemon=True).start()


    def registrar(self, ave):
        self.historial.append((datetime.datetime.now().strftime("%H:%M:%S"), self.nombre(ave)))

    # ---------- navegación ----------
    def ir(self, vista, ave=None):
        self.detener_vivo()
        if not vista.startswith("admin"):
            self.admin = False                      # al salir del panel se cierra la sesión
        elif vista != "admin_login" and not self.admin:
            vista = "admin_login"
        self.vista, self.ave_actual = vista, ave
        self.construir()
        titulo = self.t("sub_" + vista)
        if vista == "ave" and ave:
            titulo = f"{self.nombre(ave)}. {self.descripcion(ave)}"
        self.hablar(titulo)

    def construir(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.header()
        tk.Frame(self.root, bg=self.p["BORDER"], height=1).pack(fill=X)
        self.contenido = ttk.Frame(self.root, style="Screen.TFrame", padding=(24, 20, 24, 8))
        self.contenido.pack(fill=BOTH, expand=YES)
        getattr(self, "vista_" + self.vista)()
        self.pie()

    def header(self):
        p = self.p
        h = ttk.Frame(self.root, style="Header.TFrame", padding=(20, 12))
        h.pack(fill=X)

        if self.vista == "ave":
            activo = "inicio"
        elif self.vista.startswith(("config", "admin")):
            activo = "config"
        else:
            activo = self.vista

        def boton(icono, destino, clave, lado):
            estilo = "primary" if destino == activo else "secondary-link"
            b = ttk.Button(h, text=icono, bootstyle=estilo, width=3,
                           command=lambda: self.ir(destino))
            b.pack(side=lado, padx=2)
            self.tooltip(b, self.t(clave))
            return b

        boton("⌂", "inicio", "home", LEFT)
        caja = ttk.Frame(h, style="Header.TFrame")
        caja.pack(side=LEFT, padx=(14, 0))
        tk.Label(caja, text=self.t("title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(15, True)).pack(anchor="w")
        tk.Label(caja, text=self.t("sub_" + self.vista), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(9)).pack(anchor="w")

        boton("⚙", "config", "settings", RIGHT)
        boton("▶", "envivo", "live", RIGHT)
        boton("📢", "sonidos", "sounds", RIGHT)
        boton("🕒", "historial", "history", RIGHT)

    def pie(self):
        p = self.p
        f = ttk.Frame(self.root, style="Screen.TFrame", padding=(24, 0, 24, 12))
        f.pack(fill=X)
        activas = sum(a["estado"] == "activa" for a in AVES)
        tk.Label(f, text=f"{activas} {self.t('n_species')}", bg=p["BG"], fg=p["MUTED"],
                 font=self.f(9)).pack(side=LEFT)
        tk.Label(f, text=f"{len(self.historial)} {self.t('n_records')}", bg=p["BG"],
                 fg=p["MUTED"], font=self.f(9)).pack(side=RIGHT)

    # ---------- tarjetas y grilla (pública y de administrador) ----------
    def grilla(self, aves, comando, con_estado=False):
        g = self.contenido
        for c in range(4):
            g.columnconfigure(c, weight=1, uniform="col")
        for r in range(2):
            g.rowconfigure(r, weight=1, uniform="row")
        for i, ave in enumerate(aves):
            sub = self.t("active" if ave["estado"] == "activa" else "inactive") if con_estado else None
            self.tarjeta(g, i // 4, i % 4, ave, comando, sub)

    def tarjeta(self, parent, row, col, ave, comando, sub=None):
        p = self.p
        card = tk.Frame(parent, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], highlightcolor=p["BORDER"], cursor="hand2")
        card.grid(row=row, column=col, padx=10, pady=10, sticky="nsew")
        img = tk.Frame(card, bg=p["PLACEHOLDER"], cursor="hand2")
        img.pack(fill=BOTH, expand=YES, padx=10, pady=(10, 0))
        foto = self.imagen(ave["imagen"], 140, 100)
        if foto:
            tk.Label(img, image=foto, bg=p["PLACEHOLDER"], cursor="hand2").pack(expand=YES)
        else:
            tk.Label(img, text="🖼", bg=p["PLACEHOLDER"], fg=p["MUTED"], font=self.f(22),
                     cursor="hand2").pack(expand=YES)
        info = tk.Frame(card, bg=p["SURFACE"], cursor="hand2")
        info.pack(fill=X, padx=10, pady=(8, 12))
        tk.Label(info, text=self.nombre(ave), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(11, True), cursor="hand2").pack()
        tk.Label(info, text=sub or self.t("sub_ave"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(9), cursor="hand2").pack()

        def todos(w):
            r = [w]
            for c in w.winfo_children():
                r.extend(todos(c))
            return r

        hijos = todos(card)
        superficie = (card, info, *info.winfo_children())

        def entrar(_):
            card.configure(highlightbackground=p["ACCENT"], highlightcolor=p["ACCENT"])
            for w in superficie:
                w.configure(bg=p["HOVER"])

        def salir(e):
            if card.winfo_containing(e.x_root, e.y_root) in hijos:
                return
            card.configure(highlightbackground=p["BORDER"], highlightcolor=p["BORDER"])
            for w in superficie:
                w.configure(bg=p["SURFACE"])

        for w in hijos:
            w.bind("<Enter>", entrar, add="+")
            w.bind("<Leave>", salir, add="+")
            w.bind("<Button-1>", lambda e, a=ave: comando(a))

    # ---------- vista: inicio ----------
    def vista_inicio(self):
        activas = [a for a in AVES if a["estado"] == "activa"]
        self.grilla(activas, lambda a: self.ir("ave", a))

    # ---------- vista: detalle ----------
    def vista_ave(self):
        p, c, ave = self.p, self.contenido, self.ave_actual
        c.columnconfigure(0, weight=1)
        c.columnconfigure(1, weight=1)
        c.rowconfigure(1, weight=1)
        ttk.Button(c, text=self.t("back"), bootstyle="secondary-outline",
                   command=lambda: self.ir("inicio")).grid(row=0, column=0, sticky="w", pady=(0, 12))

        img = tk.Frame(c, bg=p["PLACEHOLDER"], highlightthickness=1, highlightbackground=p["BORDER"])
        img.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        foto = self.imagen(ave["imagen"], 400, 320)
        if foto:
            tk.Label(img, image=foto, bg=p["PLACEHOLDER"]).pack(expand=YES)
        else:
            tk.Label(img, text="🖼", bg=p["PLACEHOLDER"], fg=p["MUTED"], font=self.f(48)).pack(expand=YES)

        der = tk.Frame(c, bg=p["BG"])
        der.grid(row=1, column=1, sticky="nsew")
        tk.Label(der, text=self.nombre(ave), bg=p["BG"], fg=p["TEXT"], font=self.f(20, True),
                 anchor="w").pack(fill=X)
        tk.Label(der, text=self.descripcion(ave), bg=p["BG"], fg=p["MUTED"], font=self.f(11),
                 anchor="w", justify="left", wraplength=int(360 * self.escala)).pack(fill=X, pady=(8, 20))

        def registrar():
            self.registrar(ave)
            self.barra(f"✔ {self.t('registered')}: {self.nombre(ave)}", 2500)
            self.construir()

        ttk.Button(der, text=self.t("listen"), bootstyle="primary",
                   command=lambda: self.hablar(f"{self.nombre(ave)}. {self.descripcion(ave)}", True)
                   ).pack(fill=X, pady=4)
        # Reproductor de sonido del ave
        ruta_audio = obtener_ruta_sonido(ave.get("audio", ""))

        reproductor = Reproductor(
            parent=der,
            ruta_audio=ruta_audio,
            fuente=self.f
        )

        reproductor.construir()
        ttk.Button(der, text=self.t("register"), bootstyle="success-outline",
                   command=registrar).pack(fill=X, pady=4)

    # ---------- vista: historial ----------
    def vista_historial(self):
        p, c = self.p, self.contenido
        if not self.historial:
            tk.Label(c, text="🕒\n" + self.t("empty"), bg=p["BG"], fg=p["MUTED"],
                     font=self.f(13)).pack(expand=YES)
            return
        tabla = ttk.Treeview(c, columns=("hora", "especie"), show="headings", bootstyle="primary")
        tabla.heading("hora", text=self.t("time"))
        tabla.heading("especie", text=self.t("species"))
        tabla.column("hora", width=140, anchor="center")
        tabla.column("especie", anchor="w")
        for hora, especie in reversed(self.historial):
            tabla.insert("", END, values=(hora, str(especie)))
        tabla.pack(fill=BOTH, expand=YES)

        def limpiar():
            self.historial.clear()
            self.construir()

        ttk.Button(c, text=self.t("clear"), bootstyle="danger-outline",
                   command=limpiar).pack(anchor="e", pady=(10, 0))

    # ---------- vista: sonidos ----------
    def vista_sonidos(self):
        p, c = self.p, self.contenido
        c.columnconfigure(0, weight=1, uniform="s")
        c.columnconfigure(1, weight=1, uniform="s")
        activas = [a for a in AVES if a["estado"] == "activa"]
        for i, ave in enumerate(activas):
            fila = tk.Frame(c, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"])
            fila.grid(row=i // 2, column=i % 2, sticky="ew", padx=8, pady=6)
            tk.Label(fila, text=f"🐦  {self.nombre(ave)}", bg=p["SURFACE"], fg=p["TEXT"],
                     font=self.f(11, True)).pack(side=LEFT, padx=14, pady=12)
            ttk.Button(fila, text="▶", bootstyle="primary", width=4,
                       command=lambda a=ave: self.reproducir_sonido(a)).pack(side=RIGHT, padx=12)

    # ---------- vista: cámara en vivo ----------
    def vista_envivo(self):
        p, c = self.p, self.contenido
        c.columnconfigure(0, weight=3)
        c.columnconfigure(1, weight=1)
        c.rowconfigure(0, weight=1)

        cam = tk.Frame(c, bg="#0B0F14", highlightthickness=1, highlightbackground=p["BORDER"])
        cam.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.lbl_cam = tk.Label(cam, bg="#0B0F14", fg="#C5CDD8", text=self.t("cam_idle"),
                                font=self.f(12))
        self.lbl_cam.pack(fill=BOTH, expand=YES)
        self.lbl_estado_video = tk.Label(cam, text="Detección detenida", bg="#0B0F14",
                                         fg="#C5CDD8", font=self.f(9))
        self.lbl_estado_video.pack(fill=X)
        self.btn_vivo = ttk.Button(cam, text=self.t("start"), bootstyle="success",
                                   command=self.alternar_vivo)
        self.btn_vivo.pack(side=BOTTOM, pady=12)

        panel = tk.Frame(c, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"])
        panel.grid(row=0, column=1, sticky="nsew")
        tk.Label(panel, text=self.t("last_det"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(11, True)).pack(anchor="w", padx=12, pady=(12, 6))
        self.lista_vivo = tk.Listbox(panel, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(10),
                                     relief="flat", highlightthickness=0, activestyle="none",
                                     selectbackground=p["ACCENT"])
        self.lista_vivo.pack(fill=BOTH, expand=YES, padx=12, pady=(0, 12))

        self.refrescar_vivo()

    def refrescar_vivo(self):
        if self.vista != "envivo":
            return
        if self._job:                      # evita bucles duplicados
            self.app.after_cancel(self._job)
            self._job = None

        with self._frame_lock:
            frame = self._frame_anotado.copy() if self._frame_anotado is not None else None
            estado = self._estado_video
            historial = list(self.historial[-8:])

        if frame is not None:
            ancho = max(320, self.lbl_cam.winfo_width())
            alto = max(240, self.lbl_cam.winfo_height())
            frame = cv2.resize(frame, (ancho, alto))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            self.photo_vivo = ImageTk.PhotoImage(Image.fromarray(rgb))
            self.lbl_cam.configure(image=self.photo_vivo, text="")
        elif estado == "error":
            self.lbl_cam.configure(image="", text="Error al abrir el video de respaldo")
        elif not self.en_vivo:
            self.lbl_cam.configure(image="", text=self.t("cam_idle"))

        if estado == "connected":
            estado_texto, color = "Cámara conectada | YOLO activo", "#20A464"
        elif estado == "fallback":
            estado_texto, color = "Cámara desconectada | Video de respaldo", "#D98E04"
        elif estado == "error":
            estado_texto, color = "Error de video", "#E05252"
        else:
            estado_texto, color = "Detección detenida", "#C5CDD8"
        self.lbl_estado_video.configure(text=estado_texto, fg=color)

        self.btn_vivo.configure(text=self.t("stop") if self.en_vivo else self.t("start"),
                                bootstyle="danger" if self.en_vivo else "success")

        self.lista_vivo.delete(0, END)
        for hora, especie in reversed(historial):
            self.lista_vivo.insert(END, f"{hora}   {especie}")

        self._job = self.app.after(50, self.refrescar_vivo)

    def alternar_vivo(self):
        if self.en_vivo:
            self.detener_vivo()
        else:
            stop = self._video_stop = threading.Event()   # un evento por hilo
            self.en_vivo = True
            self._video_thread = threading.Thread(target=self._worker_video, args=(stop,), daemon=True)
            self._video_thread.start()
        self.refrescar_vivo()

    def detener_vivo(self):
        self.en_vivo = False
        self._video_stop.set()
        if self._job:
            self.app.after_cancel(self._job)
            self._job = None
        with self._frame_lock:
            self._frame_anotado = None
            self._estado_video = "idle"

    # ---------- vista: configuración (menú) ----------
    def vista_config(self):
        c = self.contenido
        ttk.Button(c, text=self.t("admin_panel"), bootstyle="secondary-outline",
                   command=lambda: self.ir("admin_login")).pack(side=BOTTOM, anchor="e")
        centro = tk.Frame(c, bg=self.p["BG"])
        centro.pack(expand=YES)
        for clave, destino in (("accessibility", "config_accesibilidad"),
                               ("appearance", "config_apariencia"),
                               ("advanced", "config_avanzada")):
            ttk.Button(centro, text=self.t(clave), bootstyle="primary-outline", width=26,
                       command=lambda d=destino: self.ir(d)).pack(pady=8, ipady=8)

    def caja_config(self, titulo):
        p, c = self.p, self.contenido
        ttk.Button(c, text=self.t("back"), bootstyle="secondary-outline",
                   command=lambda: self.ir("config")).pack(anchor="w", pady=(0, 12))
        caja = tk.Frame(c, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=24, pady=18)
        caja.pack(fill=X)
        tk.Label(caja, text=titulo, bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(13, True)).pack(anchor="w", pady=(0, 8))
        return caja

    def etiqueta(self, caja, texto):
        tk.Label(caja, text=texto, bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(10)).pack(anchor="w", pady=(10, 2))

    def vista_config_accesibilidad(self):
        caja = self.caja_config("👁  " + self.t("accessibility"))
        self.etiqueta(caja, self.t("text_size"))
        for valor, clave in (("1.0", "normal"), ("1.25", "large"), ("1.5", "xlarge")):
            ttk.Radiobutton(caja, text=self.t(clave), value=valor, variable=self.v_escala,
                            command=self.cambiar_config, bootstyle="primary").pack(anchor="w", pady=2)
        for var, clave in ((self.v_contraste, "contrast"), (self.v_narrar, "narration"),
                           (self.v_subs, "subtitles")):
            ttk.Checkbutton(caja, text=self.t(clave), variable=var, command=self.cambiar_config,
                            bootstyle="round-toggle").pack(anchor="w", pady=(10, 2))

    def vista_config_apariencia(self):
        caja = self.caja_config("🎨  " + self.t("appearance"))
        self.etiqueta(caja, self.t("language"))
        for valor, texto in (("es", "Español"), ("en", "English")):
            ttk.Radiobutton(caja, text=texto, value=valor, variable=self.v_lang,
                            command=self.cambiar_config, bootstyle="primary").pack(anchor="w", pady=2)
        self.etiqueta(caja, self.t("theme"))
        for valor, clave in (("claro", "light"), ("oscuro", "dark")):
            ttk.Radiobutton(caja, text=self.t(clave), value=valor, variable=self.v_tema,
                            command=self.cambiar_config, bootstyle="primary").pack(anchor="w", pady=2)
        ttk.Button(caja, text=self.t("reset"), bootstyle="secondary-outline",
                   command=self.restablecer).pack(anchor="e", pady=(16, 0))

    def vista_config_avanzada(self):
        caja = self.caja_config("🛠  " + self.t("advanced"))
        self.etiqueta(caja, self.t("conf"))
        fila = tk.Frame(caja, bg=self.p["SURFACE"])
        fila.pack(fill=X)
        lbl = tk.Label(fila, text=f"{self.v_umbral.get():.2f}", bg=self.p["SURFACE"],
                       fg=self.p["TEXT"], font=self.f(10, True), width=5)
        lbl.pack(side=RIGHT)
        ttk.Scale(fila, from_=0.3, to=0.95, variable=self.v_umbral,
                  command=lambda v: lbl.configure(text=f"{float(v):.2f}")).pack(side=LEFT, fill=X, expand=YES)
        self.etiqueta(caja, self.t("cam_url"))
        ttk.Entry(caja, textvariable=self.v_url).pack(fill=X)
        self.etiqueta(caja, self.t("reg_interval"))
        ttk.Spinbox(caja, from_=1, to=60, textvariable=self.v_intervalo, width=6).pack(anchor="w")
        ttk.Button(caja, text=self.t("apply"), bootstyle="primary",
                   command=self.aplicar_avanzada).pack(anchor="e", pady=(16, 0))

    def aplicar_avanzada(self):
        self.umbral = round(self.v_umbral.get(), 2)
        self.url_camara = self.v_url.get().strip() or URL_CAMARA
        try:
            self.intervalo_registro = max(1, int(self.v_intervalo.get()))
        except (tk.TclError, ValueError):
            pass
        self.barra("✔ " + self.t("applied"), 2500)

    def cambiar_config(self):
        self.lang = self.v_lang.get()
        self.escala = float(self.v_escala.get())
        self.tema = self.v_tema.get()
        self.contraste = self.v_contraste.get()
        self.narrar = self.v_narrar.get()
        self.subtitulos = self.v_subs.get()
        self.aplicar_tema()
        self.app.after(10, self.construir)   # reconstruye fuera del callback del widget

    def restablecer(self):
        self.v_lang.set("es")
        self.v_escala.set("1.0")
        self.v_tema.set("claro")
        self.v_contraste.set(False)
        self.v_narrar.set(False)
        self.v_subs.set(False)
        self.cambiar_config()

    # ---------- vista: panel de administrador ----------
    def vista_admin_login(self):
        p, c = self.p, self.contenido
        caja = tk.Frame(c, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=44, pady=32)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(caja, text=self.t("admin_title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(15, True)).pack(pady=(0, 16))
        tk.Label(caja, text=self.t("user"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        e_user = ttk.Entry(caja, width=30)
        e_user.pack(pady=(2, 10))
        tk.Label(caja, text=self.t("password"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        e_pass = ttk.Entry(caja, width=30, show="•")
        e_pass.pack(pady=(2, 16))

        def ingresar(_=None):
            if e_user.get() == ADMIN_USER and e_pass.get() == ADMIN_PASS:
                self.admin = True
                self.ir("admin_aves")
            else:
                self.barra("✖ " + self.t("login_error"), 3000)

        ttk.Button(caja, text=self.t("login"), bootstyle="primary", width=16,
                   command=ingresar).pack()
        e_pass.bind("<Return>", ingresar)
        e_user.bind("<Return>", ingresar)
        e_user.focus_set()

    def vista_admin_aves(self):
        self.grilla(AVES, lambda a: self.ir("admin_edit", a), con_estado=True)

    def vista_admin_edit(self):
        p, c, ave = self.p, self.contenido, self.ave_actual
        c.columnconfigure(0, weight=1)
        c.columnconfigure(1, weight=2)
        ttk.Button(c, text=self.t("back"), bootstyle="secondary-outline",
                   command=lambda: self.ir("admin_aves")).grid(row=0, column=0, sticky="w")
        tk.Label(c, text=f"{self.t('editing')} {self.nombre(ave)}", bg=p["BG"], fg=p["TEXT"],
                 font=self.f(16, True)).grid(row=0, column=1, sticky="w", pady=(0, 12))

        # Columna izquierda: vista previa + botón Editar
        izq = tk.Frame(c, bg=p["BG"])
        izq.grid(row=1, column=0, sticky="n", padx=(0, 20))
        prev = tk.Frame(izq, bg=p["PLACEHOLDER"], highlightthickness=1, highlightbackground=p["BORDER"],
                        width=280, height=200)
        prev.pack()
        prev.pack_propagate(False)
        foto = self.imagen(ave["imagen"], 270, 190)
        if foto:
            tk.Label(prev, image=foto, bg=p["PLACEHOLDER"]).pack(expand=YES)
        else:
            tk.Label(prev, text="🖼", bg=p["PLACEHOLDER"], fg=p["MUTED"], font=self.f(36)).pack(expand=YES)
        btn = ttk.Button(izq, text=self.t("edit"), bootstyle="primary", width=18)
        btn.pack(pady=16)

        # Columna derecha: campos
        der = tk.Frame(c, bg=p["BG"])
        der.grid(row=1, column=1, sticky="new")
        der.columnconfigure(1, weight=1)

        v_nombre = tk.StringVar(value=ave["nombre"])
        v_estado = tk.StringVar(value=self.t("active" if ave["estado"] == "activa" else "inactive"))
        v_imagen = tk.StringVar(value=ave["imagen"])
        v_audio = tk.StringVar(value=ave["audio"])

        def fila(i, clave):
            tk.Label(der, text=self.t(clave), bg=p["BG"], fg=p["TEXT"], font=self.f(10, True)
                     ).grid(row=i, column=0, sticky="nw", pady=8, padx=(0, 14))

        fila(0, "name")
        e_nombre = ttk.Entry(der, textvariable=v_nombre)
        e_nombre.grid(row=0, column=1, columnspan=2, sticky="ew", pady=8)

        fila(1, "description")
        t_desc = tk.Text(der, height=4, wrap="word", font=self.f(10), bg=p["SURFACE"], fg=p["TEXT"],
                         insertbackground=p["TEXT"], relief="solid", borderwidth=1)
        t_desc.insert("1.0", ave["descripcion"])
        t_desc.grid(row=1, column=1, columnspan=2, sticky="ew", pady=8)

        fila(2, "status")
        cb_estado = ttk.Combobox(der, textvariable=v_estado, state="readonly",
                                 values=[self.t("active"), self.t("inactive")])
        cb_estado.grid(row=2, column=1, columnspan=2, sticky="ew", pady=8)

        def examinar(var, tipos):
            ruta = filedialog.askopenfilename(filetypes=tipos)
            if ruta:
                var.set(ruta)

        fila(3, "image")
        e_img = ttk.Entry(der, textvariable=v_imagen)
        e_img.grid(row=3, column=1, sticky="ew", pady=8)
        b_img = ttk.Button(der, text=self.t("choose"), bootstyle="secondary-outline",
                           command=lambda: examinar(v_imagen, [("Imágenes", "*.png *.jpg *.jpeg *.gif *.webp")]))
        b_img.grid(row=3, column=2, padx=(8, 0))

        fila(4, "audio")
        e_aud = ttk.Entry(der, textvariable=v_audio)
        e_aud.grid(row=4, column=1, sticky="ew", pady=8)
        b_aud = ttk.Button(der, text=self.t("choose"), bootstyle="secondary-outline",
                           command=lambda: examinar(v_audio, [("Audio", "*.wav *.mp3 *.ogg")]))
        b_aud.grid(row=4, column=2, padx=(8, 0))

        entradas = (e_nombre, e_img, e_aud)
        botones = (b_img, b_aud)

        def editable(si):
            for e in entradas:
                e.configure(state="normal" if si else "readonly")
            t_desc.configure(state="normal" if si else "disabled")
            cb_estado.configure(state="readonly" if si else "disabled")
            for b in botones:
                b.configure(state="normal" if si else "disabled")

        def guardar():
            ave["nombre"] = v_nombre.get().strip()
            ave["descripcion"] = t_desc.get("1.0", "end").strip()
            ave["estado"] = "activa" if v_estado.get() == self.t("active") else "inactiva"
            ave["imagen"] = v_imagen.get().strip()
            ave["audio"] = v_audio.get().strip()
            self.barra("✔ " + self.t("saved"), 2500)
            self.construir()

        def alternar():
            if str(e_nombre.cget("state")) == "readonly":
                editable(True)
                btn.configure(text=self.t("save"), bootstyle="success")
            else:
                guardar()

        btn.configure(command=alternar)
        editable(False)

    # ---------- hilo de detección ----------
    def _worker_video(self, stop):
        cap = None
        fallback = None

        try:
            fallback = cv2.VideoCapture(VIDEO_RESPALDO)

            if not fallback.isOpened():
                with self._frame_lock:
                    self._estado_video = "error"
                return

            proximo_intento = 0.0

            while not stop.is_set():

                # Intentar conectar o reconectar la cámara IP (si está definida)
                if self.url_camara and cap is None and time.monotonic() >= proximo_intento:
                    candidato = cv2.VideoCapture(self.url_camara, cv2.CAP_FFMPEG)

                    if candidato.isOpened():
                        cap = candidato
                    else:
                        candidato.release()
                        proximo_intento = time.monotonic() + INTERVALO_RECONEXION

                # Seleccionar la fuente de video
                if cap is not None:
                    ret, frame = cap.read()

                    if not ret or frame is None:
                        cap.release()
                        cap = None
                        proximo_intento = time.monotonic() + INTERVALO_RECONEXION
                        continue

                    estado = "connected"

                else:
                    ret, frame = fallback.read()

                    if not ret:
                        fallback.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ret, frame = fallback.read()

                    if not ret or frame is None:
                        time.sleep(0.05)
                        continue

                    estado = "fallback"

                # Inferencia
                resultado = self.model(frame, verbose=False)[0]
                detecciones = sv.Detections.from_ultralytics(resultado)

                # Filtrar por confianza
                if detecciones.confidence is not None:
                    detecciones = detecciones[detecciones.confidence > self.umbral]

                # Con el modelo COCO estándar, conservar solo "bird".
                # Si el modelo es personalizado y sus clases son especies,
                # se consideran objetivo todas las clases de ese modelo.
                nombres = self.model.names
                nombres_valores = nombres.values() if isinstance(nombres, dict) else nombres

                tiene_clase_ave_generica = any(
                    str(nombre).lower() in {"bird", "ave", "aves"}
                    for nombre in nombres_valores
                )

                if tiene_clase_ave_generica:
                    ids_aves = [
                        int(class_id)
                        for class_id, nombre in (
                            nombres.items() if isinstance(nombres, dict) else enumerate(nombres)
                        )
                        if str(nombre).lower() in {"bird", "ave", "aves"}
                    ]

                    if detecciones.class_id is not None:
                        detecciones = detecciones[
                            [int(class_id) in ids_aves for class_id in detecciones.class_id]
                        ]

                # Crear etiquetas
                etiquetas = []

                if detecciones.class_id is not None and detecciones.confidence is not None:
                    for class_id, confianza in zip(detecciones.class_id, detecciones.confidence):
                        nombre = self.model.names[int(class_id)]

                        if str(nombre).lower() == "bird":
                            nombre = self.t("bird")

                        etiquetas.append(f"{nombre} {confianza:.2f}")

                        # Registrar la clase con un intervalo mínimo
                        ahora = time.monotonic()
                        clave = str(nombre)

                        if ahora - self._ultimo_registro.get(clave, 0) >= self.intervalo_registro:
                            self._ultimo_registro[clave] = ahora
                            hora = datetime.datetime.now().strftime("%H:%M:%S")

                            with self._frame_lock:
                                self.historial.append((hora, clave))

                            # La narración debe ejecutarse en el hilo de la interfaz
                            self.app.after(0, self.hablar, f"{self.t('detected')} {clave}")

                # Dibujar las detecciones
                anotado = self.box_annotator.annotate(scene=frame.copy(), detections=detecciones)
                anotado = self.label_annotator.annotate(
                    scene=anotado, detections=detecciones, labels=etiquetas
                )

                if stop.is_set():
                    break

                # Publicar el último fotograma para la interfaz
                with self._frame_lock:
                    self._frame_anotado = anotado
                    self._estado_video = estado

        except Exception as error:
            print(f"Error durante la detección: {error}")

            with self._frame_lock:
                self._estado_video = "error"

        finally:
            if cap is not None:
                cap.release()

            if fallback is not None:
                fallback.release()

    def run(self):
        self.app.mainloop()


if __name__ == "__main__":
    PanelAves().run()