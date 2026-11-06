"""
Interfaz.py — Centro de Avistamiento de Aves, Parque Angostura (vista del visitante).

Diseño según el Manual de Marca Colbún (colores, tipografía, logo arriba a la
derecha, degradados a 45°). Los colores y fuentes viven en Estilo.py, el contenido
de las aves (en inglés) en Negocio/Catalogo.py y la detección en Componentes/Camara.py.
"""
import datetime
import os
import queue
import random
import re
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog

import ttkbootstrap as ttk
from PIL import Image, ImageOps, ImageTk

try:
    import cv2
except ImportError:
    cv2 = None
# Libreria para los sonidos
import pygame

import Estilo
# Contenido de las aves para el visitante
from Negocio import Catalogo
# Conexion con la DB
from Negocio.Database import obtener_conexion
# Avistamientos del día
from Negocio import Historial
# Componente de la barra de reproduccion
from Componentes.Reproductor import Reproductor, precargar_duraciones
# Motor de detección (cámara IP / video de respaldo + YOLO)
from Componentes.Camara import MotorDeteccion
# Voz de la aplicación (accesibilidad)
from Componentes.Narrador import Narrador

# Base de las carpetas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_IMAGENES = os.path.join(BASE_DIR, "Style", "Image")
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")
CARPETA_FUENTES = os.path.join(BASE_DIR, "Style", "Fonts")
RUTA_LOGO = os.path.join(BASE_DIR, "Style", "Brand", "logo_colbun.png")

# Inicializar el sistema de audio
try:
    pygame.mixer.init()
    print("[OK] Sistema de audio inicializado")
except pygame.error as e:
    print(f"[ERROR] No se pudo inicializar el audio: {e}")

# ---------- Configuración de detección (valores iniciales) ----------
# URL de la cámara IP. Si no hay cámara activa, el sistema conmuta solo al video de respaldo.
URL_CAMARA = "http://192.168.1.82:8080/video"
# Video que se reproduce cuando la cámara IP no está conectada
VIDEO_RESPALDO = os.path.join(BASE_DIR, "Aves.mp4")
UMBRAL_CONFIANZA = 0.70
INTERVALO_REGISTRO = 10  # segundos de pausa entre un avistamiento y el siguiente
INTERVALO_CARRUSEL_MIN = 1   # una foto del carrusel cada N minutos (subir a 60 en producción)

# Credenciales provisorias del panel de administrador.
# En producción: validar contra PostgreSQL con contraseña hasheada.
ADMIN_USER = "admin"
ADMIN_PASS = "admin"


# ---------- Textos (todo en inglés) ----------
# Para agregar otro idioma basta con sumar otra clave (por ejemplo "es") con las
# mismas llaves: el selector de idioma aparece solo en Configuración.
IDIOMAS = {"es": "Español", "en": "English"}
TEXTOS = {
    "en": dict(
        app_title="Angostura Park Birds",
        nav_home="Home", nav_today="Today's birds", nav_live="Live camera", nav_settings="Settings",
        voice_on="🔊 Voice: On", voice_off="🔇 Voice: Off",
        hero_title="MEET THE BIRDS OF ANGOSTURA",
        hero_sub="Tap a bird to hear its song, discover its secrets and take a quick quiz.",
        seen_today="● Seen today", species_today="species spotted today",
        back_birds="←  All birds", back="←  Back",
        photos_today="📸  Photos from today", photo_one="📸  Photo",
        photo_ref="Reference photo", spotted_at="Spotted today at",
        no_photos="No photos of this bird yet today. They appear here automatically as soon as the camera spots it.",
        habitat="Habitat", diet="Diet", local_name="Known in Chile as",
        did_you_know="💡  DID YOU KNOW?",
        read_aloud="🔊  Read this to me",
        quiz_btn="🧠  Test your knowledge · 5 questions",
        quiz_for="QUIZ", question_of="Question", of="of",
        next_q="Next question  →", see_score="See my score  →",
        correct="✔  Correct! ", wrong="✘  Not quite. ",
        your_score="Your score", play_again="Try again", back_to_bird="Back to the bird",
        score_5="Perfect! You are a true bird expert. 🏆",
        score_good="Great job! You know your birds. 🌟",
        score_low="Nice try! Read about this bird and give it another go. 🐦",
        today_title="TODAY AT THE WETLAND",
        today_sub="Here are the birds our camera has spotted today.",
        sightings="sightings", different_species="different species",
        busiest="Busiest hour", most_seen="Most seen",
        last_seen="Last seen at", seen_once="Seen once today", seen_times="Seen {n} times today",
        empty_title="No birds spotted yet today",
        empty_text="Open the live camera: they could show up any minute!",
        open_live="📹  Open the live camera",
        live_on="●  LIVE from the wetland", live_rec="▶  Showing recorded footage",
        live_connecting="Connecting to the camera…", live_error="The video is not available right now.",
        no_cv="The camera view needs OpenCV installed.",
        new_sighting="NEW SIGHTING",
        settings_title="Settings",
        accessibility="Accessibility", appearance="Appearance", language="Language",
        admin_panel="Staff area",
        text_size="Text size", normal="Normal", large="Large", xlarge="Extra large",
        contrast="High contrast", contrast_d="Strong colors that are easier to see.",
        narration="Voice narrator", narration_d="Reads screens, questions and new sightings aloud.",
        test_voice="🔊  Test the voice", test_voice_text="Hello! I am your bird guide.",
        subtitles="Sound captions", subtitles_d="Shows a caption on screen whenever a bird sound plays.",
        caption_text="♪  Playing the call of the",
        theme="Theme", light="Light", dark="Dark",
        theme_note="High contrast mode is on, so the theme choice has no effect.",
        reset="Reset to defaults", no_tts="Voice is not installed. Run: pip install pyttsx3",
        voice_hello="Voice on.",
        on="ON", off="OFF",
        # --- panel de administrador ---
        admin_title="Staff access", user="Username", password="Password", login="Log in",
        login_error="Incorrect username or password",
        admin_birds="Registered birds", detection="⚙  Detection settings", exit_admin="Exit",
        editing="Editing", name="Name", description="Description", status="Status",
        image="Image", audio="Audio", edit="Edit", save="Save changes", saved="Changes saved",
        active="Active", inactive="Inactive", choose="Browse…",
        conf="Confidence threshold", cam_url="Camera URL",
        reg_interval="Pause between sightings (seconds)",
        apply="Apply", applied="Settings applied",
        detection_help="Only staff should change these values.",
        intro_home="Home. Tap a bird to learn about it.",
        intro_live="Live camera. New sightings will pop up here.",
        intro_settings="Settings.",
        dias=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        meses=["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"],
        voz_dato="Did you know?", voz_pregunta="Question {n}.", voz_puntaje="You scored {n} out of {total}.",
        voz_nuevo="New sighting.", voz_hoy="Today's birds. {s} sightings of {n} different species.",
        lang_btn="ES", lang_note="Language", lang_d="Choose the language of the screens and the voice.",
        rp_hear="Hear its call", rp_nosound="No sound available for this bird yet.",
        rp_noload="The sound could not be loaded.", rp_play="▶ Play", rp_stop="■ Stop",
        rp_pause="⏸ Pause", rp_resume="▶ Resume", rp_volume="Volume",
        voice_pressed="", pause_read="⏸  Pause", resume_read="▶  Resume",
    ),
    "es": dict(
        app_title="Aves del Parque Angostura",
        nav_home="Inicio", nav_today="Aves de hoy", nav_live="Cámara en vivo", nav_settings="Configuración",
        voice_on="🔊 Voz: Sí", voice_off="🔇 Voz: No",
        hero_title="CONOCE LAS AVES DE ANGOSTURA",
        hero_sub="Toca un ave para escuchar su canto, descubrir sus secretos y responder una trivia rápida.",
        seen_today="● Vista hoy", species_today="especies avistadas hoy",
        back_birds="←  Todas las aves", back="←  Volver",
        photos_today="📸  Fotos de hoy", photo_one="📸  Foto",
        photo_ref="Foto de referencia", spotted_at="Avistada hoy a las",
        no_photos="Aún no hay fotos de esta ave hoy. Aparecerán aquí automáticamente apenas la cámara la vea.",
        habitat="Hábitat", diet="Alimentación", local_name="También llamada",
        did_you_know="💡  ¿SABÍAS QUE…?",
        read_aloud="🔊  Léemelo en voz alta",
        quiz_btn="🧠  Pon a prueba tus conocimientos · 5 preguntas",
        quiz_for="TRIVIA", question_of="Pregunta", of="de",
        next_q="Siguiente pregunta  →", see_score="Ver mi puntaje  →",
        correct="✔  ¡Correcto! ", wrong="✘  No es esa. ",
        your_score="Tu puntaje", play_again="Intentar de nuevo", back_to_bird="Volver al ave",
        score_5="¡Perfecto! Eres un verdadero experto en aves. 🏆",
        score_good="¡Muy bien! Conoces bien a las aves. 🌟",
        score_low="¡Buen intento! Lee sobre esta ave y vuelve a intentarlo. 🐦",
        today_title="HOY EN EL HUMEDAL",
        today_sub="Estas son las aves que nuestra cámara ha visto hoy.",
        sightings="avistamientos", different_species="especies distintas",
        busiest="Hora con más actividad", most_seen="La más vista",
        last_seen="Vista por última vez a las", seen_once="Vista 1 vez hoy", seen_times="Vista {n} veces hoy",
        empty_title="Aún no hay aves avistadas hoy",
        empty_text="Abre la cámara en vivo: ¡pueden aparecer en cualquier momento!",
        open_live="📹  Abrir la cámara en vivo",
        live_on="●  EN VIVO desde el humedal", live_rec="▶  Mostrando video grabado",
        live_connecting="Conectando con la cámara…", live_error="El video no está disponible por ahora.",
        no_cv="La vista de cámara necesita OpenCV instalado.",
        new_sighting="NUEVO AVISTAMIENTO",
        settings_title="Configuración",
        accessibility="Accesibilidad", appearance="Apariencia", language="Idioma",
        admin_panel="Zona del personal",
        text_size="Tamaño del texto", normal="Normal", large="Grande", xlarge="Muy grande",
        contrast="Alto contraste", contrast_d="Colores fuertes, más fáciles de ver.",
        narration="Narrador de voz", narration_d="Lee en voz alta las pantallas, los botones, las preguntas y los nuevos avistamientos.",
        test_voice="🔊  Probar la voz", test_voice_text="¡Hola! Soy tu guía de aves.",
        subtitles="Subtítulos de sonido", subtitles_d="Muestra un subtítulo en pantalla cuando suena un ave.",
        caption_text="♪  Sonando el canto de",
        theme="Tema", light="Claro", dark="Oscuro",
        theme_note="El alto contraste está activado, por eso el tema no tiene efecto.",
        reset="Restablecer valores", no_tts="La voz no está instalada. Ejecuta: pip install pyttsx3",
        voice_hello="Voz activada.",
        on="SÍ", off="NO",
        admin_title="Acceso del personal", user="Usuario", password="Contraseña", login="Ingresar",
        login_error="Usuario o contraseña incorrectos",
        admin_birds="Aves registradas", detection="⚙  Configuración de detección", exit_admin="Salir",
        editing="Editando", name="Nombre", description="Descripción", status="Estado",
        image="Imagen", audio="Audio", edit="Editar", save="Guardar cambios", saved="Cambios guardados",
        active="Activa", inactive="Inactiva", choose="Examinar…",
        conf="Umbral de confianza", cam_url="URL de la cámara",
        reg_interval="Pausa entre avistamientos (segundos)",
        apply="Aplicar", applied="Configuración aplicada",
        detection_help="Solo el personal debe cambiar estos valores.",
        intro_home="Inicio. Toca un ave para conocerla.",
        intro_live="Cámara en vivo. Los nuevos avistamientos aparecerán aquí.",
        intro_settings="Configuración.",
        dias=["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
        meses=["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
               "septiembre", "octubre", "noviembre", "diciembre"],
        voz_dato="¿Sabías que?", voz_pregunta="Pregunta {n}.", voz_puntaje="Obtuviste {n} de {total}.",
        voz_nuevo="Nuevo avistamiento.", voz_hoy="Aves de hoy. {s} avistamientos de {n} especies distintas.",
        lang_btn="EN", lang_note="Idioma", lang_d="Elige el idioma de las pantallas y de la voz.",
        rp_hear="Escucha su canto", rp_nosound="Aún no hay sonido para esta ave.",
        rp_noload="No se pudo cargar el sonido.", rp_play="▶ Reproducir", rp_stop="■ Detener",
        rp_pause="⏸ Pausa", rp_resume="▶ Continuar", rp_volume="Volumen",
        voice_pressed="", pause_read="⏸  Pausar", resume_read="▶  Continuar",
    ),
}

# ---------- Datos ----------
ESTADO_ACTIVA = "activa"


# FUNCION PARA OBTENER LAS AVES GUARDADAS EN LA DB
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
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta)
                columnas = [columna.name for columna in cursor.description]
                return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
    except Exception as error:
        # Sin base de datos la aplicación sigue funcionando con el catálogo incluido.
        print(f"[AVISO] No se pudo leer la base de datos ({error}). Se usa el catálogo local.")
        return []


def cargar_catalogo(lang="es"):
    por_id = {fila["id_ave"]: fila for fila in obtener_aves()}
    ids = sorted(set(por_id) | set(Catalogo.AVES_INFO))
    catalogo = []
    for id_ave in ids:
        fila = por_id.get(id_ave, {})
        info = Catalogo.info(id_ave, lang) or {}
        nombre_local = fila.get("nombre") or info.get("local_name") or ""
        catalogo.append({
            "id": id_ave,
            # Textos del visitante: en inglés desde Catalogo.py (si el ave no está ahí, los de la base)
            "nombre": info.get("name") or nombre_local or f"Bird {id_ave}",
            "nombre_local": nombre_local,
            "cientifico": fila.get("nombrecientifico") or info.get("scientific") or "",
            "descripcion": info.get("description") or fila.get("descripcion") or "",
            "dato": info.get("fun_fact") or "",
            "habitat": info.get("habitat") or "",
            "dieta": info.get("diet") or "",
            "trivia": info.get("trivia") or [],
            "estado": ESTADO_ACTIVA,
            "imagen": fila.get("urlimagen") or info.get("image") or "",
            "audio": fila.get("urlsonido") or info.get("sound") or "",
        })
    catalogo.sort(key=lambda a: a["nombre"])
    return catalogo


# mandamos los datos a la interfaz
AVES = cargar_catalogo("es")


def aplicar_idioma_catalogo(lang):
    """Cambia los textos de las aves al idioma elegido (respeta lo editado por el personal)."""
    for ave in AVES:
        info = Catalogo.info(ave["id"], lang)
        if not info:
            continue
        if not ave.get("editado"):
            ave["nombre"] = info["name"]
            ave["descripcion"] = info["description"]
        ave["dato"], ave["habitat"] = info["fun_fact"], info["habitat"]
        ave["dieta"], ave["trivia"] = info["diet"], info["trivia"]
    AVES.sort(key=lambda a: a["nombre"])


def obtener_ruta_sonido(nombre_archivo):
    if not nombre_archivo:
        return None
    ruta = nombre_archivo if os.path.isabs(nombre_archivo) else os.path.join(CARPETA_SONIDOS, nombre_archivo)
    return ruta if os.path.isfile(ruta) else None


HORA24 = True   # español: 14:05  ·  inglés: 2:05 PM


def hora12(momento):
    if HORA24:
        return momento.strftime("%H:%M")
    return momento.strftime("%I:%M %p").lstrip("0")


def hora_corta(hora):
    if HORA24:
        return f"{hora:02d}:00"
    return f"{hora % 12 or 12} {'AM' if hora < 12 else 'PM'}"


# =====================================================================
# Componentes reutilizables
# =====================================================================
class BarraDesplazamiento(tk.Canvas):
    """Barra de desplazamiento liviana (una píldora dibujada en un Canvas).

    Reemplaza a ttk.Scrollbar de ttkbootstrap, que tardaba ~50 ms en redibujarse
    cada vez que cambiaba de posición y hacía que el scroll se viera a tirones.
    Acepta los mismos comandos que una Scrollbar normal ("moveto" y "scroll").
    """

    def __init__(self, parent, comando, bg, color, color_activo, ancho=14):
        super().__init__(parent, width=ancho, bg=bg, highlightthickness=0, bd=0)
        self.comando, self.color, self.color_activo = comando, color, color_activo
        self.ancho, self.ini, self.fin = ancho, 0.0, 1.0
        self._agarre = None
        self.pulgar = self.create_line(0, 0, 0, 0, width=6, capstyle="round", fill=color)
        self.bind("<Configure>", lambda e: self._dibujar())
        self.bind("<Enter>", lambda e: self.itemconfigure(self.pulgar, fill=color_activo, width=8))
        self.bind("<Leave>", lambda e: self._agarre is None and self.itemconfigure(
            self.pulgar, fill=color, width=6))
        self.bind("<ButtonPress-1>", self._presionar)
        self.bind("<B1-Motion>", self._arrastrar)
        self.bind("<ButtonRelease-1>", self._soltar)

    def set(self, ini, fin):
        ini, fin = float(ini), float(fin)
        if (ini, fin) != (self.ini, self.fin):
            self.ini, self.fin = ini, fin
            self._dibujar()

    def get(self):
        return self.ini, self.fin

    def _dibujar(self):
        alto = self.winfo_height()
        if self.fin - self.ini >= 0.999 or alto < 20:
            self.itemconfigure(self.pulgar, state="hidden")
            return
        x, borde = self.ancho / 2, 6
        y1 = borde + self.ini * (alto - 2 * borde)
        y2 = max(y1 + 24, borde + self.fin * (alto - 2 * borde))
        self.coords(self.pulgar, x, y1, x, min(y2, alto - borde))
        self.itemconfigure(self.pulgar, state="normal")

    def _presionar(self, e):
        alto = max(1, self.winfo_height())
        pos = e.y / alto
        if self.ini <= pos <= self.fin:
            self._agarre = pos - self.ini          # arrastrar la píldora
        else:                                       # clic fuera: avanza una página
            self.comando("scroll", -1 if pos < self.ini else 1, "pages")

    def _arrastrar(self, e):
        if self._agarre is not None:
            self.comando("moveto", e.y / max(1, self.winfo_height()) - self._agarre)

    def _soltar(self, e):
        self._agarre = None
        if not (0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height()):
            self.itemconfigure(self.pulgar, fill=self.color, width=6)


class Desplazable(tk.Frame):
    """Contenedor con barra de desplazamiento vertical (la rueda la maneja PanelAves).

    No usa Canvas: el frame `interior` se mueve directamente con `place` dentro de `visor`.
    Así Windows desplaza todo el bloque de una vez (sin el "fantasma" que se repetía
    arriba/abajo al hacer scroll) y el movimiento es pixel a pixel, sin saltos.
    """

    def __init__(self, parent, bg, color="#B9C3CA", color_activo="#1E70B6"):
        super().__init__(parent, bg=bg)
        self.visor = tk.Frame(self, bg=bg, highlightthickness=0, bd=0)
        self.barra = BarraDesplazamiento(self, self._desde_barra, bg, color, color_activo)
        self.barra.pack(side="right", fill="y")
        self.visor.pack(side="left", fill="both", expand=True)
        self.destino, self.job = None, None
        self.y = 0
        self.interior = tk.Frame(self.visor, bg=bg)
        self.interior.place(x=0, y=0, relwidth=1)
        self.interior.bind("<Configure>", lambda e: self.mover_a(self.y), add="+")
        self.visor.bind("<Configure>", lambda e: self.mover_a(self.y), add="+")

    def medidas(self):
        """(alto total del contenido, alto visible)."""
        return self.interior.winfo_reqheight(), self.visor.winfo_height()

    def mover_a(self, y):
        total, vista = self.medidas()
        y = int(round(min(max(0, y), max(0, total - vista))))
        if y != self.y:
            self.y = y
            self.interior.place_configure(y=-y)
        if total > 0:
            self.barra.set(y / total, min(1.0, (y + vista) / total))
        else:
            self.barra.set(0, 1)

    def _desde_barra(self, accion, cantidad, unidad=None):
        """Arrastre o clic en la barra: mueve al instante y cancela la animación de la rueda."""
        if self.job:
            try:
                self.after_cancel(self.job)
            except Exception:
                pass
        self.destino, self.job = None, None
        total, vista = self.medidas()
        if accion == "moveto":
            self.mover_a(float(cantidad) * total)
        elif accion == "scroll":
            paso = vista * 0.9 if unidad == "pages" else 40
            self.mover_a(self.y + int(cantidad) * paso)


class GrillaResponsive:
    """Grilla de tarjetas que cambia de columnas y de tamaño según el ancho de la ventana."""

    def __init__(self, parent, bg, items, crear, minimo=210, gap=16, margen=48, ratio=0.72, max_cols=4):
        self.marco = tk.Frame(parent, bg=bg)
        self.items, self.crear = items, crear
        self.minimo, self.gap, self.margen = minimo, gap, margen
        self.ratio, self.max_cols = ratio, max_cols
        self._firma = None

    def ajustar(self, ancho):
        util = max(300, ancho - self.margen)
        cols = max(1, min(self.max_cols, (util + self.gap) // (self.minimo + self.gap)))
        w = ((util - self.gap * (cols - 1)) // cols // 40) * 40
        h = int(w * self.ratio)
        firma = (cols, w)
        if firma == self._firma:
            return
        self._firma = firma
        for hijo in self.marco.winfo_children():
            hijo.destroy()
        for c in range(self.max_cols + 1):
            self.marco.columnconfigure(c, weight=0, uniform="")
        for c in range(cols):
            self.marco.columnconfigure(c, weight=1, uniform="col")
        for i, item in enumerate(self.items):
            tarjeta = self.crear(self.marco, item, w, h)
            tarjeta.grid(row=i // cols, column=i % cols, padx=self.gap // 2,
                         pady=self.gap // 2, sticky="n")


class Carrusel:
    """Carrusel de fotos con flechas, puntos y avance automático."""

    def __init__(self, app, parent, items, ancho, alto):
        self.app, self.items, self.i = app, items, 0
        self.ancho, self.alto, self.job = ancho, alto, None
        p = app.p
        self.marco = tk.Frame(parent, bg=p["SURFACE"], highlightthickness=1,
                              highlightbackground=p["BORDER"])
        self.visor = tk.Frame(self.marco, bg=p["PLACEHOLDER"], width=ancho, height=alto)
        self.visor.pack()
        self.visor.pack_propagate(False)
        self.lbl = tk.Label(self.visor, bg=p["PLACEHOLDER"], fg=p["MUTED"], font=app.f(36))
        self.lbl.pack(fill="both", expand=True)
        self.leyenda = tk.Label(self.marco, bg=p["SURFACE"], fg=p["TEXT"], font=app.f(10, True),
                                pady=8)
        self.leyenda.pack(fill="x")
        self.puntos = tk.Frame(self.marco, bg=p["SURFACE"])
        if len(items) > 1:
            for texto, lado, delta in (("‹", "w", -1), ("›", "e", 1)):
                b = tk.Button(self.visor, text=texto, command=lambda d=delta: self.mover(d, manual=True),
                              bg=p["SURFACE"], fg=p["TEXT"], relief="flat", bd=0, cursor="hand2",
                              font=app.f(20, True), width=2, activebackground=p["HOVER"])
                b.place(relx=0 if lado == "w" else 1, rely=0.5, anchor=lado, x=8 if lado == "w" else -8)
            self.puntos.pack(pady=(0, 10))
        self.mostrar()
        if len(items) > 1:
            self.job = app.app.after(5000, self._auto)

    def mostrar(self):
        p = self.app.p
        item = self.items[self.i]
        foto = self.app.foto(item["ruta"], self.ancho, self.alto)
        if foto:
            self.lbl.configure(image=foto, text="")
            self.lbl.image = foto
        else:
            self.lbl.configure(image="", text="🖼")
        self.leyenda.configure(text=item["leyenda"])
        if not self.puntos.winfo_children():          # los puntos se crean una sola vez
            for _ in self.items:
                tk.Label(self.puntos, text="●", bg=p["SURFACE"], font=self.app.f(10)).pack(
                    side="left", padx=2)
        for k, punto in enumerate(self.puntos.winfo_children()):
            punto.configure(fg=p["ACCENT"] if k == self.i else p["BORDER"])

    def mover(self, delta, manual=False):
        self.i = (self.i + delta) % len(self.items)
        self.mostrar()
        if manual:                       # si el visitante toma el control, se reinicia el reloj
            self.detener()
            self.job = self.app.app.after(8000, self._auto)

    def _auto(self):
        try:
            if self.marco.winfo_exists():
                self.mover(1)
                self.job = self.app.app.after(5000, self._auto)
        except tk.TclError:
            pass

    def detener(self):
        if self.job:
            try:
                self.app.app.after_cancel(self.job)
            except Exception:
                pass
            self.job = None


# =====================================================================
# Aplicación
# =====================================================================
class PanelAves:
    def __init__(self):
        Estilo.cargar_fuentes(CARPETA_FUENTES)

        # Estado y preferencias
        self.lang, self.escala, self.tema = "es", 1.0, "claro"
        self.contraste = self.narrar = self.subtitulos = False
        self.vista, self.ave_actual, self.admin = "inicio", None, False
        self.trivia = None
        self._tema = None
        self._imgs = {}
        self._originales = {}
        self._fuentes_tk = {}
        self._silencio_hasta = 0.0
        self._degradados = {}
        self._job_vista = self._job_ancho = self._job_toast = None
        self._job_voz = self._ultimo_voz = None
        self._job_tarjeta = self._job_resize = None
        self._carrusel = None
        self._desplazable = None
        self._compacto = False
        self._logo = None
        self._n_historial = 0
        self.url_camara, self.umbral = URL_CAMARA, UMBRAL_CONFIANZA
        self.intervalo_registro = INTERVALO_REGISTRO
        self.tarjeta_cam = None

        self.app = ttk.Window(themename="litera")
        self.app.title("Angostura Park · Bird Watching Center")
        self.app.minsize(820, 560)
        w, h = 1100, 720
        x = max(0, (self.app.winfo_screenwidth() - w) // 2)
        y = max(0, (self.app.winfo_screenheight() - h) // 2 - 20)
        self.app.geometry(f"{w}x{h}+{x}+{y}")
        self.app.protocol("WM_DELETE_WINDOW", self.cerrar_app)

        self.temas = Estilo.registrar_temas(self.app.style)
        self.fuentes = Estilo.elegir_fuentes()
        self.narrador = Narrador()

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

        self.root = tk.Frame(self.app)
        self.root.pack(fill="both", expand=True)
        # Aviso temporal (subtítulos y mensajes) que flota sobre la pantalla
        self.toast = tk.Label(self.app, padx=18, pady=10)

        self.aplicar_tema()
        self.construir()

        # Atajos: F11 pantalla completa, Esc para salir de ella; rueda del mouse
        self.app.bind("<F11>", lambda e: self.app.attributes(
            "-fullscreen", not bool(self.app.attributes("-fullscreen"))))
        self.app.bind("<Escape>", lambda e: self.app.attributes("-fullscreen", False))
        self.app.bind_all("<MouseWheel>", self._rueda)
        self.app.bind_all("<Enter>", self._voz_entrar, add="+")
        self.app.bind_all("<Button-1>", self._voz_click, add="+")
        self.app.bind("<Configure>", self._al_redimensionar)

        # Motor de detección: arranca solo y trabaja todo el día (no hay botón de iniciar/detener).
        self.motor = MotorDeteccion(
            url=self.url_camara, video_respaldo=VIDEO_RESPALDO, umbral=self.umbral,
            espera_siguiente_votacion=self.intervalo_registro)
        Historial.precargar()
        self.motor.nombre_de = self._nombre_clase
        self.motor.iniciar()
        self.app.after(400, self._bucle_eventos)
        self.app.after(600, self._precargar)

    def _precargar(self):
        """En segundo plano decodifica las fotos y la duración de los sonidos de las aves:
        así la primera vez que el visitante abre un ave no hay espera."""
        imagenes = [self.resolver_imagen(a["imagen"]) for a in AVES]
        sonidos = [obtener_ruta_sonido(a.get("audio", "")) for a in AVES]

        def trabajo():
            for real in imagenes:
                if real and real not in self._originales:
                    try:
                        im = Image.open(real)
                        im.draft("RGB", (1120, 840))
                        self._originales[real] = im.convert("RGB")
                    except Exception:
                        pass
            precargar_duraciones(sonidos)

        threading.Thread(target=trabajo, daemon=True).start()

    # ---------- utilidades ----------
    def t(self, clave):
        return TEXTOS[self.lang][clave]

    def f(self, size, bold=False, titulo=False, italic=False):
        familia = self.fuentes["texto"]
        estilo = []
        if titulo and self.fuentes["titulo"]:
            familia = self.fuentes["titulo"]
        elif bold or titulo:
            estilo.append("bold")
        if italic:
            estilo.append("italic")
        tam = max(7, int(size * self.escala))
        return (familia, tam, " ".join(estilo)) if estilo else (familia, tam)

    def _nombre_clase(self, clase):
        ave = self.ave_por_id(Historial.CLASES_AVE.get(clase))
        return ave["nombre"] if ave else clase

    def ave_por_id(self, id_ave):
        return next((a for a in AVES if a["id"] == id_ave), None)

    def resolver_imagen(self, ruta):
        if not ruta:
            return None
        if os.path.isabs(ruta):
            candidatos = [ruta]
        else:   # imagen del catálogo (Style/Image) o captura guardada (Capturas/...)
            candidatos = [os.path.join(CARPETA_IMAGENES, ruta), os.path.join(BASE_DIR, ruta)]
        return next((c for c in candidatos if os.path.isfile(c)), None)

    def foto(self, ruta, w, h):
        """Imagen ajustada exactamente a w×h (recorta el sobrante, no deforma)."""
        real = self.resolver_imagen(ruta)
        if not real:
            return None
        clave = (real, w, h)
        if clave not in self._imgs:
            if len(self._imgs) > 160:
                self._imgs.clear()
            try:
                im = self._originales.get(real)
                if im is None:
                    if len(self._originales) > 30:
                        self._originales.clear()
                    im = Image.open(real)
                    im.draft("RGB", (w * 2, h * 2))      # JPEG: decodifica a menor tamaño
                    im = self._originales[real] = im.convert("RGB")
                self._imgs[clave] = ImageTk.PhotoImage(ImageOps.fit(im, (w, h), Image.BICUBIC))
            except Exception as e:
                print(f"[ERROR] No se pudo cargar la imagen '{real}': {e}")
                self._imgs[clave] = None
        return self._imgs[clave]

    def aplicar_tema(self):
        clave = "contraste" if self.contraste else ("oscuro" if self.tema == "oscuro" else "normal")
        p = self.p = Estilo.PALETAS[clave]
        nombre = self.temas.get(clave, p["fallback"])
        if self._tema != nombre:
            self.app.style.theme_use(nombre)
            self._tema = nombre
        s = self.app.style
        s.configure("TButton", font=self.f(10))
        s.configure("TLabel", font=self.f(10))
        self.app.configure(bg=p["BG"])
        self.root.configure(bg=p["BG"])
        self.toast.configure(bg=p["ACCENT"], fg=p["ON_ACCENT"], font=self.f(11, True))

    def boton(self, parent, texto, comando, estilo="primario", tam=11, **kw):
        p = self.p
        colores = {"primario": (p["ACCENT"], p["ON_ACCENT"]), "cta": (p["CTA"], p["ON_CTA"]),
                   "suave": (p["HOVER"], p["TEXT"]), "fantasma": (p["SURFACE"], p["TEXT"])}
        bg, fg = colores[estilo]
        hov = Estilo.hover_de(bg)
        opciones = dict(text=texto, command=comando, bg=bg, fg=fg, activebackground=hov,
                        activeforeground=fg, relief="flat", bd=0, highlightthickness=2,
                        highlightbackground=bg, highlightcolor=p["TEXT"], cursor="hand2",
                        padx=18, pady=10, font=self.f(tam, True))
        opciones.update(kw)
        b = tk.Button(parent, **opciones)

        def entrar(_):
            if str(b["state"]) == "normal":
                b.configure(bg=hov, highlightbackground=hov)

        def salir(_):
            if str(b["state"]) == "normal":
                b.configure(bg=bg, highlightbackground=bg)

        b.bind("<Enter>", entrar)
        b.bind("<Leave>", salir)
        return b

    def toast_msg(self, texto, ms=3500):
        """Mensaje temporal en la parte inferior (avisos y subtítulos de sonido)."""
        self.toast.configure(text=texto)
        self.toast.place(relx=0.5, rely=1.0, y=-24, anchor="s")
        self.toast.lift()
        if self._job_toast:
            self.app.after_cancel(self._job_toast)
        self._job_toast = self.app.after(ms, self.toast.place_forget)

    def hablar(self, texto, forzar=False, avisar=True):
        if not (self.narrar or forzar):
            return
        if not self.narrador.decir(texto, idioma=self.lang) and avisar:
            self.toast_msg(self.t("no_tts"), 5000)

    # ---- narrador al pasar el mouse / presionar ----
    @staticmethod
    def _limpiar_voz(texto):
        texto = re.sub(r"[^\w\s.,!?:'’¿¡/·-]", " ", str(texto))
        return re.sub(r"\s+", " ", texto).strip()

    def _texto_voz(self, w):
        if getattr(w, "_mudo", False):
            return None
        voz = getattr(w, "_voz", None)
        if voz:
            return voz
        try:
            if isinstance(w, tk.Button):
                texto = w.cget("text")
            elif isinstance(w, tk.Label) and len(str(w.cget("text"))) <= 60:
                texto = w.cget("text")
            else:
                return None
        except tk.TclError:
            return None
        return self._limpiar_voz(texto) or None

    def _programar_voz(self, texto):
        """Dice `texto` tras una pausa breve (evita que hable al cruzar rápido varios botones)."""
        if not self.narrar or not texto or time.monotonic() < self._silencio_hasta:
            return
        if self._job_voz:
            self.app.after_cancel(self._job_voz)
            self._job_voz = None
        if texto != self._ultimo_voz:
            self._job_voz = self.app.after(250, lambda: self._decir_voz(texto))

    def _voz_entrar(self, e):
        if self.narrar:
            self._programar_voz(self._texto_voz(e.widget))

    def _voz_click(self, e):
        if not self.narrar or not isinstance(e.widget, tk.Button):
            return
        texto = self._texto_voz(e.widget)
        if texto:
            self._decir_voz(texto)

    def _decir_voz(self, texto):
        self._job_voz = None
        self._ultimo_voz = texto
        self.hablar(texto, avisar=False)
        self.app.after(1500, lambda: setattr(self, "_ultimo_voz", None))

    def _rueda(self, e):
        """Desplazamiento suave: la rueda mueve un destino y la vista lo alcanza con animación."""
        d = self._desplazable
        try:
            if d is None or not d.winfo_exists():
                return
            total, vista = d.medidas()
            if total <= vista:
                return
            base = d.destino if d.destino is not None else d.y
            paso = -(e.delta / 120.0) * 80
            d.destino = min(max(0, base + paso), total - vista)
            if d.job is None:
                self._animar_scroll(d)
        except tk.TclError:
            pass

    def _animar_scroll(self, d):
        try:
            if not d.winfo_exists() or d.destino is None:
                d.job = None
                return
            total, vista = d.medidas()
            destino = min(max(0, d.destino), max(0, total - vista))
            falta = destino - d.y
            if abs(falta) < 1.5:
                d.mover_a(destino)
                d.destino, d.job = None, None
                return
            # avanza un 30 % de lo que falta (mínimo 1 px) → frena suave al llegar
            avance = falta * 0.3
            if abs(avance) < 1:
                avance = 1 if falta > 0 else -1
            d.mover_a(d.y + avance)
            d.update_idletasks()
            d.job = self.app.after(15, lambda: self._animar_scroll(d))
        except tk.TclError:
            d.job = None

    def _al_redimensionar(self, e):
        if e.widget is not self.app:
            return
        compacto = e.width < 980 or self.escala > 1.25
        if compacto != self._compacto:
            if self._job_resize:
                self.app.after_cancel(self._job_resize)
            self._job_resize = self.app.after(150, self.construir)

    def _scroll(self):
        p = self.p
        cont = Desplazable(self.contenido, p["BG"], Estilo.mezclar(p["BORDER"], p["MUTED"], 0.35),
                           p["ACCENT"])
        cont.pack(fill="both", expand=True)
        self._desplazable = cont
        return cont

    def _cancelar_jobs(self):
        for nombre in ("_job_vista", "_job_ancho", "_job_tarjeta"):
            job = getattr(self, nombre)
            if job:
                try:
                    self.app.after_cancel(job)
                except Exception:
                    pass
                setattr(self, nombre, None)
        if self._carrusel is not None:
            self._carrusel.detener()
            self._carrusel = None

    # ---------- navegación ----------
    def ir(self, vista, ave=None):
        if not vista.startswith("admin"):
            self.admin = False
        elif vista != "admin_login" and not self.admin:
            vista = "admin_login"
        self.vista, self.ave_actual = vista, ave
        if vista == "trivia":
            self.trivia = None
        self.construir()
        self.anunciar()

    def anunciar(self):
        v, ave = self.vista, self.ave_actual
        if v == "inicio":
            texto = self.t("intro_home")
        elif v == "ave" and ave:
            texto = f"{ave['nombre']}. {ave['descripcion']} {self.t('voz_dato')} {ave['dato']}"
        elif v == "historial":
            filas = Historial.obtener_avistamientos_hoy()
            n = len(Historial.resumir_por_ave(filas))
            texto = self.t("voz_hoy").format(s=len(filas), n=n)
        elif v == "envivo":
            texto = self.t("intro_live")
        elif v.startswith("config"):
            texto = self.t("intro_settings")
        else:
            return
        self.hablar(texto)

    def construir(self):
        self._cancelar_jobs()
        self._compacto = self.app.winfo_width() < 980 or self.escala > 1.25
        viejo = self.root
        self.root = tk.Frame(self.app, bg=self.p["BG"])   # se arma sin mostrarse (sin parpadeos)
        self.tarjeta_cam = None
        self.header()
        self.franja()
        self.contenido = tk.Frame(self.root, bg=self.p["BG"])
        self.contenido.pack(fill="both", expand=True)
        self._desplazable = None
        getattr(self, "vista_" + self.vista)()
        if getattr(self, "motor", None) is not None:
            self.motor.visible = self.vista == "envivo"
        self.root.pack(fill="both", expand=True)
        viejo.destroy()

    # ---------- encabezado ----------
    def _cargar_logo(self):
        if self._logo is None and os.path.isfile(RUTA_LOGO):
            try:
                im = Image.open(RUTA_LOGO).convert("RGBA")
                alto = 46
                im = im.resize((int(im.width * alto / im.height), alto), Image.LANCZOS)
                self._logo = ImageTk.PhotoImage(im)
            except Exception as error:
                print(f"[AVISO] No se pudo cargar el logo: {error}")
        return self._logo

    def header(self):
        p = self.p
        h = tk.Frame(self.root, bg=p["SURFACE"], padx=18, pady=10)
        h.pack(fill="x")
        if self.vista in ("ave", "trivia"):
            activo = "inicio"
        elif self.vista.startswith(("config", "admin")):
            activo = "config"
        else:
            activo = self.vista

        nav = tk.Frame(h, bg=p["SURFACE"])
        nav.pack(side="left")
        for icono, clave, destino in (("⌂", "nav_home", "inicio"), ("🐦", "nav_today", "historial"),
                                      ("📹", "nav_live", "envivo"), ("⚙", "nav_settings", "config")):
            texto = icono if self._compacto else f"{icono}  {self.t(clave)}"
            estilo = "primario" if destino == activo else "fantasma"
            self.boton(nav, texto, lambda d=destino: self.ir(d), estilo, tam=11,
                       padx=14 if self._compacto else 18).pack(side="left", padx=3)

        # Derecha (según el manual de marca el logo va arriba a la derecha)
        der = tk.Frame(h, bg=p["SURFACE"])
        der.pack(side="right")
        logo = self._cargar_logo()
        marco_logo = tk.Frame(der, bg="#FFFFFF", padx=8, pady=4)   # fondo blanco: el logo es gris
        marco_logo.pack(side="right", padx=(14, 0))
        if logo:
            etiqueta = tk.Label(marco_logo, image=logo, bg="#FFFFFF")
            etiqueta.image = logo
            etiqueta.pack()
        else:
            tk.Label(marco_logo, text="Colbún", bg="#FFFFFF", fg=Estilo.GRIS,
                     font=self.f(16, titulo=True)).pack()
        voz = self.t("voice_on") if self.narrar else self.t("voice_off")
        if self._compacto:
            voz = voz.split(":")[0]
        self.boton(der, voz, self.alternar_voz, "primario" if self.narrar else "suave",
                   tam=10).pack(side="right")
        self.boton(der, "🌐 " + self.t("lang_btn"), self.alternar_idioma, "suave",
                   tam=10).pack(side="right", padx=(0, 8))

    def franja(self):
        """Franja decorativa con los colores de la marca."""
        p = self.p
        c = tk.Canvas(self.root, height=5, highlightthickness=0, bd=0, bg=p["SURFACE"])
        c.pack(fill="x")

        def dibujar(e):
            c.delete("all")
            tercio = e.width / 3
            for i, color in enumerate((p["C1"], p["C2"], p["C3"])):
                c.create_rectangle(i * tercio, 0, (i + 1) * tercio + 1, 5, fill=color, width=0)

        c.bind("<Configure>", dibujar)

    def alternar_idioma(self):
        self.v_lang.set("en" if self.lang == "es" else "es")
        self.cambiar_config()

    def alternar_voz(self):
        self.narrar = not self.narrar
        self.v_narrar.set(self.narrar)
        self.construir()
        if self.narrar:
            self.hablar(self.t("voice_hello"))
        else:
            self.narrador.callar()

    # ---------- bloques de diseño ----------
    def hero(self, parent, ancho, titulo, subtitulo, boton=None):
        """Banda de título con degradado a 45° (azul de marca). Todo va dibujado en un
        solo canvas (texto y botón incluidos): así el desplazamiento es mucho más fluido."""
        p = self.p
        c = tk.Canvas(parent, width=ancho, height=100, highlightthickness=0, bd=0, bg=p["BG"])
        t = c.create_text(28, 26, anchor="nw", text=titulo, fill="#FFFFFF",
                          font=self.f(20, titulo=True), width=max(200, ancho - 56))
        fin = c.bbox(t)[3]
        s = c.create_text(28, fin + 8, anchor="nw", text=subtitulo, fill="#FFFFFF",
                          font=self.f(11), width=max(200, ancho - 56))
        fin = c.bbox(s)[3]
        if boton:
            texto, comando = boton
            tid = c.create_text(0, 0, text=texto, font=self.f(11, True), fill=p["ON_CTA"],
                                anchor="nw", tags="btn")
            x1, y1, x2, y2 = c.bbox(tid)
            bx, by = 28, fin + 14
            rect = c.create_rectangle(bx, by, bx + (x2 - x1) + 36, by + (y2 - y1) + 20,
                                      fill=p["CTA"], outline="", tags="btn")
            c.coords(tid, bx + 18, by + 10)
            c.tag_raise(tid)
            fin = by + (y2 - y1) + 20
            hov = Estilo.hover_de(p["CTA"])
            voz = self._limpiar_voz(texto)

            def entrar(_):
                c.itemconfig(rect, fill=hov)
                c.configure(cursor="hand2")
                self._programar_voz(voz)

            def salir(_):
                c.itemconfig(rect, fill=p["CTA"])
                c.configure(cursor="")

            c.tag_bind("btn", "<Enter>", entrar)
            c.tag_bind("btn", "<Leave>", salir)
            c.tag_bind("btn", "<Button-1>", lambda e: comando())
        alto = fin + 26
        c.configure(height=alto)
        clave = (ancho, alto, p["HERO_A"], p["HERO_B"])
        if clave not in self._degradados:
            if len(self._degradados) > 12:
                self._degradados.clear()
            self._degradados[clave] = ImageTk.PhotoImage(
                Estilo.degradado(ancho, alto, p["HERO_A"], p["HERO_B"]))
        grad = self._degradados[clave]
        c.image = grad
        fondo = c.create_image(0, 0, anchor="nw", image=grad)
        c.tag_lower(fondo)
        return c

    # ---- tarjetas dibujadas en un solo canvas ----
    def _fuente(self, spec):
        if spec not in self._fuentes_tk:
            self._fuentes_tk[spec] = tkfont.Font(font=spec)
        return self._fuentes_tk[spec]

    @staticmethod
    def _lineas(texto, fuente, ancho, maxlin):
        """Parte el texto en líneas que caben en `ancho`; si sobran, termina con «…»."""
        lineas, actual = [], ""
        for palabra in str(texto).split():
            prueba = (actual + " " + palabra).strip()
            if fuente.measure(prueba) <= ancho:
                actual = prueba
            else:
                if actual:
                    lineas.append(actual)
                actual = palabra
        if actual:
            lineas.append(actual)
        if len(lineas) > maxlin:
            lineas = lineas[:maxlin]
            ultima = lineas[-1]
            while ultima and fuente.measure(ultima + "…") > ancho:
                ultima = ultima[:-1]
            lineas[-1] = ultima.rstrip() + "…"
        return lineas

    def _tarjeta(self, parent, w, h, ave, comando, ruta_foto, badge, textos, voz):
        """Tarjeta con foto arriba y textos abajo. `textos`: [(texto, fuente, color, líneas_máx)].
        Las líneas reservadas son fijas, así todas las tarjetas de una grilla miden lo mismo."""
        p = self.p
        bloques, y = [], 12
        for texto, spec, color, maxlin in textos:
            fuente = self._fuente(spec)
            alto_linea = fuente.metrics("linespace")
            bloques.append((self._lineas(texto, fuente, w - 24, maxlin), spec, color, y, alto_linea))
            y += alto_linea * maxlin + 4
        total = h + y + 8 + 5
        c = tk.Canvas(parent, width=w, height=total, bg=p["SURFACE"], highlightthickness=0, bd=0,
                      cursor="hand2")
        c.create_rectangle(0, 0, w, total, fill=p["SURFACE"], outline="", tags="fondo")
        foto = self.foto(ruta_foto, w, h)
        if foto:
            c.create_image(0, 0, anchor="nw", image=foto)
            c.image = foto
        else:
            c.create_rectangle(0, 0, w, h, fill=p["PLACEHOLDER"], outline="")
            c.create_text(w / 2, h / 2, text="🖼", font=self.f(28), fill=p["MUTED"])
        if badge:
            tid = c.create_text(18, 14, anchor="nw", text=badge, font=self.f(9, True), fill=p["ON_OK"])
            x1, y1, x2, y2 = c.bbox(tid)
            rect = c.create_rectangle(10, 10, x2 + 8, y2 + 4, fill=p["OK"], outline="")
            c.tag_lower(rect, tid)
        for lineas, spec, color, y0, alto_linea in bloques:
            for k, linea in enumerate(lineas):
                c.create_text(12, h + y0 + k * alto_linea, anchor="nw", text=linea, font=spec, fill=color)
        indice = AVES.index(ave) if ave in AVES else 0
        c.create_rectangle(0, total - 5, w, total, fill=(p["C1"], p["C2"], p["C3"])[indice % 3], outline="")
        c.create_rectangle(1, 1, w - 1, total - 1, outline=p["BORDER"], width=2, tags="borde")

        def entrar(_):
            c.itemconfig("borde", outline=p["ACCENT"])
            c.itemconfig("fondo", fill=p["HOVER"])

        def salir(_):
            c.itemconfig("borde", outline=p["BORDER"])
            c.itemconfig("fondo", fill=p["SURFACE"])

        c.bind("<Enter>", entrar, add="+")
        c.bind("<Leave>", salir, add="+")
        c.bind("<Button-1>", lambda e: comando())
        c._voz = voz
        return c

    def tarjeta_ave(self, parent, ave, w, h, comando, sub=None, badge=None):
        p = self.p
        textos = [(ave["nombre"], self.f(13, True), p["TEXT"], 2),
                  (sub or ave["cientifico"], self.f(9, italic=not sub), p["MUTED"], 1)]
        return self._tarjeta(parent, w, h, ave, comando, ave["imagen"], badge, textos, ave["nombre"])

    def tarjeta_avistamiento(self, parent, item, w, h):
        """Tarjeta de 'Aves de hoy': foto del día, nombre, última vez, cuántas veces y dato curioso."""
        p = self.p
        ave, veces = item["ave"], item["veces"]
        badge = self.t("seen_once") if veces == 1 else self.t("seen_times").format(n=veces)
        textos = [(ave["nombre"], self.f(13, True), p["TEXT"], 2),
                  (f"🕒  {self.t('last_seen')} {hora12(item['ultima'])}", self.f(10), p["MUTED"], 2)]
        if ave["dato"]:
            textos.append(("💡 " + ave["dato"], self.f(9), p["TEXT"], 3))
        foto = item["foto"] if self.resolver_imagen(item["foto"]) else ave["imagen"]
        return self._tarjeta(parent, w, h, ave, lambda: self.ir("ave", ave), foto, badge, textos,
                             ave["nombre"])

    def _pagina_con_grilla(self, items, crear, titulo, subtitulo, boton=None, minimo=210):
        """Página desplazable: banda de título + grilla responsive. Devuelve (pagina, grilla)."""
        p = self.p
        cont = self._scroll()
        pagina = cont.interior
        hero_box = tk.Frame(pagina, bg=p["BG"])
        hero_box.pack(fill="x", padx=24, pady=(20, 0))
        extra = tk.Frame(pagina, bg=p["BG"])
        extra.pack(fill="x", padx=24)
        grilla = GrillaResponsive(pagina, p["BG"], items, crear, minimo=minimo)
        grilla.marco.pack(fill="x", padx=24, pady=(10, 24))
        estado = {"ancho": 0}

        def aplicar(ancho):
            if abs(ancho - estado["ancho"]) > 20:
                estado["ancho"] = ancho
                for hijo in hero_box.winfo_children():
                    hijo.destroy()
                self.hero(hero_box, ancho - 48, titulo, subtitulo, boton).pack()
            grilla.ajustar(ancho)

        def al_cambiar(e):
            if self._job_ancho:
                self.app.after_cancel(self._job_ancho)
            self._job_ancho = self.app.after(120, lambda: aplicar(cont.visor.winfo_width()))

        cont.visor.bind("<Configure>", al_cambiar, add="+")
        aplicar(max(400, self.app.winfo_width() - 20))   # primer dibujo con un ancho estimado
        return extra, grilla

    # ---------- vista: inicio ----------
    def vista_inicio(self):
        activas = [a for a in AVES if a["estado"] == ESTADO_ACTIVA]
        hoy = {r["id_ave"] for r in Historial.resumir_por_ave(Historial.obtener_avistamientos_hoy())}
        n_hoy = len(hoy)
        boton = (f"🐦  {n_hoy} {self.t('species_today')}  →", lambda: self.ir("historial")) if n_hoy else None

        def crear(parent, ave, w, h):
            return self.tarjeta_ave(parent, ave, w, h, lambda a=ave: self.ir("ave", a),
                                    badge=self.t("seen_today") if ave["id"] in hoy else None)

        self._pagina_con_grilla(activas, crear, self.t("hero_title"), self.t("hero_sub"), boton)

    # ---------- vista: detalle ----------
    def vista_ave(self):
        p, ave = self.p, self.ave_actual
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=18)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back_birds"), lambda: self.ir("inicio"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))

        columnas = tk.Frame(pagina, bg=p["BG"])
        columnas.pack(fill="both", expand=True)
        columnas.columnconfigure(0, weight=1, uniform="d")
        columnas.columnconfigure(1, weight=1, uniform="d")
        ancho_col = max(300, (self.app.winfo_width() - 56 - 28) // 2)

        # --- izquierda: carrusel con las fotos del día (una por hora) ---
        izq = tk.Frame(columnas, bg=p["BG"])
        izq.grid(row=0, column=0, sticky="n", padx=(0, 14))
        fotos_hoy = Historial.fotos_del_dia(ave["id"], minutos=INTERVALO_CARRUSEL_MIN)
        items = []
        if self.resolver_imagen(ave["imagen"]):
            items.append({"ruta": ave["imagen"], "leyenda": self.t("photo_ref")})
        for fila in fotos_hoy:
            items.append({"ruta": fila["urlimagen"],
                          "leyenda": f"{self.t('spotted_at')} {hora12(fila['momento'])}"})
        if not items:
            items.append({"ruta": "", "leyenda": ""})
        tk.Label(izq, text=self.t("photos_today") if fotos_hoy else self.t("photo_one"), bg=p["BG"],
                 fg=p["TEXT"], font=self.f(12, True)).pack(anchor="w", pady=(0, 8))
        ancho_c = min(560, ancho_col)
        self._carrusel = Carrusel(self, izq, items, ancho_c, int(ancho_c * 0.75))
        self._carrusel.marco.pack(anchor="w")
        if not fotos_hoy:
            tk.Label(izq, text=self.t("no_photos"), bg=p["BG"], fg=p["MUTED"], font=self.f(10),
                     wraplength=ancho_c, justify="left").pack(anchor="w", pady=(10, 0))

        # --- derecha: datos del ave ---
        der = tk.Frame(columnas, bg=p["BG"])
        der.grid(row=0, column=1, sticky="nw", padx=(14, 0))
        envoltura = max(260, ancho_col - 20)
        tk.Label(der, text=ave["nombre"], bg=p["BG"], fg=p["TEXT"], font=self.f(22, titulo=True),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x")
        subtitulo = ave["cientifico"]
        if ave["nombre_local"] and ave["nombre_local"].lower() != ave["nombre"].lower():
            subtitulo += f"   ·   {self.t('local_name')} {ave['nombre_local']}"
        tk.Label(der, text=subtitulo, bg=p["BG"], fg=p["MUTED"], font=self.f(10, italic=True),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(2, 12))
        for icono, clave, valor in (("🌿", "habitat", ave["habitat"]), ("🍽", "diet", ave["dieta"])):
            if valor:
                tk.Label(der, text=f"{icono}  {self.t(clave)}: {valor}", bg=p["HOVER"], fg=p["TEXT"],
                         font=self.f(10), padx=12, pady=6, wraplength=envoltura, justify="left",
                         anchor="w").pack(anchor="w", pady=2)
        tk.Label(der, text=ave["descripcion"], bg=p["BG"], fg=p["TEXT"], font=self.f(12),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(14, 14))

        if ave["dato"]:
            dato = tk.Frame(der, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"])
            dato.pack(fill="x", pady=(0, 14))
            tk.Frame(dato, bg=p["C3"], width=6).pack(side="left", fill="y")
            texto = tk.Frame(dato, bg=p["SURFACE"], padx=14, pady=10)
            texto.pack(side="left", fill="x", expand=True)
            tk.Label(texto, text=self.t("did_you_know"), bg=p["SURFACE"], fg=p["TEXT"],
                     font=self.f(10, True)).pack(anchor="w")
            tk.Label(texto, text=ave["dato"], bg=p["SURFACE"], fg=p["TEXT"], font=self.f(11),
                     wraplength=envoltura - 50, justify="left", anchor="w").pack(anchor="w", pady=(4, 0))

        fila_voz = tk.Frame(der, bg=p["BG"])
        fila_voz.pack(fill="x", pady=(0, 10))
        lectura = {"pausada": False}

        def leer():
            texto = f"{ave['nombre']}. {ave['descripcion']} {self.t('voz_dato')} {ave['dato']}"
            lectura["pausada"] = False
            boton_pausa.configure(text=self.t("pause_read"))
            # Mientras se lee, el narrador del mouse no interrumpe (≈13 letras por segundo).
            self._silencio_hasta = time.monotonic() + len(texto) / 13 + 1
            self.hablar(texto, forzar=True)

        def pausar():
            if lectura["pausada"]:
                lectura["pausada"] = False
                boton_pausa.configure(text=self.t("pause_read"))
                self.narrador.reanudar()
            else:
                lectura["pausada"] = True
                boton_pausa.configure(text=self.t("resume_read"))
                self._silencio_hasta = 0.0
                self.narrador.pausar()

        self.boton(fila_voz, self.t("read_aloud"), leer, "suave").pack(side="left", fill="x", expand=True)
        boton_pausa = self.boton(fila_voz, self.t("pause_read"), pausar, "suave")
        boton_pausa._mudo = True      # su nombre no se narra para no cortar la lectura
        boton_pausa.pack(side="left", padx=(8, 0))

        # Reproductor de sonido del ave
        sonido = tk.Frame(der, bg=p["SURFACE"], highlightthickness=1,
                          highlightbackground=p["BORDER"], padx=14, pady=8)
        sonido.pack(fill="x", pady=(0, 12))
        Reproductor(
            parent=sonido,
            ruta_audio=obtener_ruta_sonido(ave.get("audio", "")),
            fuente=self.f,
            on_play=lambda: self.subtitular(ave),
            textos={k[3:]: v for k, v in TEXTOS[self.lang].items() if k.startswith("rp_")},
            paleta=p
        ).construir()

        if ave["trivia"]:
            self.boton(der, self.t("quiz_btn"), lambda: self.ir("trivia", ave), "cta",
                       tam=12).pack(fill="x", pady=(4, 0))

    def subtitular(self, ave):
        if self.subtitulos:
            self.toast_msg(f"{self.t('caption_text')} {ave['nombre']}", 6000)

    # ---------- vista: trivia ----------
    @staticmethod
    def _sorteo(todas, vistas, n=5):
        """Elige n preguntas al azar de la piscina (sin repetir las ya vistas si es posible)
        y mezcla el orden de las opciones."""
        nuevas = [i for i in range(len(todas)) if i not in vistas]
        if len(nuevas) < n:
            vistas.clear()
            nuevas = list(range(len(todas)))
        elegidas = random.sample(nuevas, min(n, len(nuevas)))
        vistas.update(elegidas)
        resultado = []
        for i in elegidas:
            q = todas[i]
            orden = random.sample(range(len(q["options"])), len(q["options"]))
            resultado.append({"q": q["q"], "options": [q["options"][k] for k in orden],
                              "answer": orden.index(q["answer"]), "why": q["why"]})
        return resultado

    def vista_trivia(self):
        p, ave = self.p, self.ave_actual
        if self.trivia is None:
            vistas = set()
            self.trivia = {"i": 0, "aciertos": 0, "respondida": False, "vistas": vistas,
                           "preguntas": self._sorteo(ave["trivia"], vistas)}
        st = self.trivia
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=18)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back_to_bird"), lambda: self.ir("ave", ave), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))
        tarjeta = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1,
                           highlightbackground=p["BORDER"], padx=36, pady=28)
        tarjeta.pack(anchor="n")
        ancho_texto = max(380, min(700, self.app.winfo_width() - 200))

        def etiqueta(texto, tam, bold=False, color=None, **kw):
            return tk.Label(tarjeta, text=texto, bg=p["SURFACE"], fg=color or p["TEXT"],
                            font=self.f(tam, bold), wraplength=ancho_texto, justify="left",
                            anchor="w", **kw)

        def mostrar_pregunta():
            for hijo in tarjeta.winfo_children():
                hijo.destroy()
            if st["i"] >= len(st["preguntas"]):
                return mostrar_resultado()
            q = st["preguntas"][st["i"]]
            st["respondida"] = False
            etiqueta(f"{self.t('quiz_for')} · {ave['nombre'].upper()}", 10, True,
                     p["MUTED"]).pack(anchor="w")
            etiqueta(f"{self.t('question_of')} {st['i'] + 1} {self.t('of')} {len(st['preguntas'])}",
                     11, True).pack(anchor="w", pady=(2, 6))
            barra = tk.Frame(tarjeta, bg=p["PLACEHOLDER"], height=8)
            barra.pack(fill="x", pady=(0, 18))
            tk.Frame(barra, bg=p["C1"], height=8).place(
                relx=0, rely=0, relheight=1, relwidth=st["i"] / len(st["preguntas"]))
            etiqueta(q["q"], 17, True).pack(anchor="w", pady=(0, 16), fill="x")
            botones = []
            for k, texto in enumerate(q["options"]):
                b = self.boton(tarjeta, f"{'ABC'[k]}    {texto}", lambda k=k: responder(k), "suave",
                               tam=12, anchor="w", justify="left", wraplength=ancho_texto - 40)
                b.pack(fill="x", pady=5)
                botones.append(b)
            marco_resp = tk.Frame(tarjeta, bg=p["SURFACE"])
            marco_resp.pack(fill="x")

            def responder(k):
                if st["respondida"]:
                    return
                st["respondida"] = True
                ok = k == q["answer"]
                if ok:
                    st["aciertos"] += 1
                for j, b in enumerate(botones):
                    if j == q["answer"]:
                        b.configure(state="disabled", bg=p["OK"], disabledforeground=p["ON_OK"])
                    elif j == k:
                        b.configure(state="disabled", bg=p["BAD"], disabledforeground=p["ON_BAD"])
                    else:
                        b.configure(state="disabled", disabledforeground=p["MUTED"])
                veredicto = self.t("correct") if ok else self.t("wrong")
                tk.Label(marco_resp, text=veredicto + q["why"], bg=p["SURFACE"], fg=p["TEXT"],
                         font=self.f(11, True), wraplength=ancho_texto, justify="left",
                         anchor="w").pack(anchor="w", fill="x", pady=(14, 10))
                ultima = st["i"] + 1 >= len(st["preguntas"])
                self.boton(marco_resp, self.t("see_score") if ultima else self.t("next_q"),
                           siguiente, "cta").pack(anchor="e")
                self.hablar(veredicto + q["why"])

            self.hablar(self.t("voz_pregunta").format(n=st["i"] + 1) + f" {q['q']} " + " ".join(
                f"{'ABC'[k]}. {o}." for k, o in enumerate(q["options"])))

        def siguiente():
            st["i"] += 1
            mostrar_pregunta()

        def mostrar_resultado():
            n, total = st["aciertos"], len(st["preguntas"])
            mensaje = (self.t("score_5") if n == total else
                       self.t("score_good") if n >= total - 2 else self.t("score_low"))
            etiqueta(self.t("your_score").upper(), 10, True, p["MUTED"]).pack(anchor="center")
            tk.Label(tarjeta, text=f"{n} / {total}", bg=p["SURFACE"], fg=p["ACCENT"],
                     font=self.f(44, titulo=True)).pack(pady=(6, 6))
            tk.Label(tarjeta, text=mensaje, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(13, True),
                     wraplength=ancho_texto, justify="center").pack(pady=(0, 20))

            def repetir():
                st.update(i=0, aciertos=0, respondida=False,
                          preguntas=self._sorteo(ave["trivia"], st["vistas"]))
                mostrar_pregunta()

            self.boton(tarjeta, self.t("play_again"), repetir, "cta").pack(fill="x", pady=4)
            self.boton(tarjeta, self.t("back_to_bird"), lambda: self.ir("ave", ave),
                       "suave").pack(fill="x", pady=4)
            self.hablar(self.t("voz_puntaje").format(n=n, total=total) + " " + mensaje)

        mostrar_pregunta()

    # ---------- vista: historial (aves de hoy) ----------
    def vista_historial(self):
        p = self.p
        filas = Historial.obtener_avistamientos_hoy(forzar=True)
        self._n_historial = len(filas)
        resumen = []
        for r in Historial.resumir_por_ave(filas):
            ave = self.ave_por_id(r["id_ave"])
            if ave:
                resumen.append(dict(r, ave=ave))
        hoy = datetime.date.today()
        dia, mes = self.t("dias")[hoy.weekday()], self.t("meses")[hoy.month - 1]
        fecha = f"{dia}, {mes} {hoy.day}" if self.lang == "en" else f"{dia.capitalize()} {hoy.day} de {mes}"

        if not resumen:
            self._desplazable = None
            centro = tk.Frame(self.contenido, bg=p["BG"])
            centro.pack(expand=True)
            tk.Label(centro, text="🔭", bg=p["BG"], font=self.f(54)).pack()
            tk.Label(centro, text=self.t("empty_title"), bg=p["BG"], fg=p["TEXT"],
                     font=self.f(18, titulo=True)).pack(pady=(8, 4))
            tk.Label(centro, text=self.t("empty_text"), bg=p["BG"], fg=p["MUTED"],
                     font=self.f(12)).pack(pady=(0, 18))
            self.boton(centro, self.t("open_live"), lambda: self.ir("envivo"), "cta", tam=12).pack()
            self._job_vista = self.app.after(20000, self._refrescar_historial)
            return

        subtitulo = f"{fecha}  ·  {self.t('today_sub')}"
        extra, _ = self._pagina_con_grilla(
            resumen, self.tarjeta_avistamiento, self.t("today_title"), subtitulo)
        # Datos curiosos del día
        chips = [f"🐦  {len(filas)} {self.t('sightings')}",
                 f"🦆  {len(resumen)} {self.t('different_species')}"]
        pico = Historial.hora_pico(filas)
        if pico is not None:
            chips.append(f"⏰  {self.t('busiest')}: {hora_corta(pico)}")
        mas = max(resumen, key=lambda r: r["veces"])
        if len(resumen) > 1 or mas["veces"] > 1:
            chips.append(f"⭐  {self.t('most_seen')}: {mas['ave']['nombre']}")
        fila = tk.Frame(extra, bg=p["BG"])
        fila.pack(fill="x", pady=(14, 0))
        for texto in chips:
            tk.Label(fila, text=texto, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(10, True),
                     padx=14, pady=8, highlightthickness=1,
                     highlightbackground=p["BORDER"]).pack(side="left", padx=(0, 10), pady=2)
        self._job_vista = self.app.after(20000, self._refrescar_historial)

    def _refrescar_historial(self):
        """Si llegó un avistamiento nuevo mientras el visitante mira, se actualiza solo."""
        if self.vista != "historial":
            return
        if len(Historial.obtener_avistamientos_hoy(forzar=True)) != self._n_historial:
            self.construir()
        else:
            self._job_vista = self.app.after(20000, self._refrescar_historial)

    # ---------- vista: cámara en vivo ----------
    def vista_envivo(self):
        p = self.p
        marco = tk.Frame(self.contenido, bg=p["VIDEO"])
        marco.pack(fill="both", expand=True, padx=18, pady=18)
        self.lbl_video = tk.Label(marco, bg=p["VIDEO"], fg="#C5CDD8", font=self.f(14),
                                  text=self.t("live_connecting"))
        self.lbl_video.pack(fill="both", expand=True)
        self._foto_video, self._n_video = None, -1
        self.pill_cam =tk.Label(marco, text="", bg="#20A464", fg="#FFFFFF", font=self.f(10, True),
                                 padx=12, pady=6)
        self.pill_cam.place(x=16, y=16)

        # Tarjeta no invasiva de "nuevo avistamiento" (aparece abajo a la derecha y se oculta sola)
        t = self.tarjeta_cam = tk.Frame(marco, bg=p["SURFACE"], highlightthickness=2,
                                        highlightbackground=p["C3"], cursor="hand2")
        self.cam_foto = tk.Label(t, bg=p["PLACEHOLDER"])
        self.cam_foto.pack(side="left")
        textos = tk.Frame(t, bg=p["SURFACE"], padx=14)
        textos.pack(side="left")
        tk.Label(textos, text=self.t("new_sighting"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(9, True)).pack(anchor="w")
        self.cam_nombre = tk.Label(textos, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(14, True),
                                   wraplength=220, justify="left")
        self.cam_nombre.pack(anchor="w")
        self.cam_hora = tk.Label(textos, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10))
        self.cam_hora.pack(anchor="w")
        for w in (t, self.cam_foto, textos, *textos.winfo_children()):
            w.bind("<Button-1>", lambda e: self._ocultar_tarjeta())
        self._pintar_camara()

    def _pintar_camara(self):
        if self.vista != "envivo":
            return
        try:
            # El motor entrega el cuadro ya escalado y en RGB (lo prepara en su propio hilo)
            ancho, alto = self.lbl_video.winfo_width(), self.lbl_video.winfo_height()
            if ancho > 50 and alto > 50:
                self.motor.tam_vista = (ancho, alto)
            rgb, estado, n = self.motor.obtener_vista()
            if cv2 is None:
                self.lbl_video.configure(text=self.t("no_cv"))
            elif rgb is not None and n != self._n_video:      # solo si llegó un cuadro nuevo
                self._n_video = n
                img = Image.fromarray(rgb)
                foto = self._foto_video
                if foto is not None and (foto.width(), foto.height()) == img.size:
                    foto.paste(img)                          # reutiliza la misma imagen de Tk
                else:
                    foto = self._foto_video = ImageTk.PhotoImage(img)
                    self.lbl_video.configure(image=foto, text="")
                    self.lbl_video.image = foto
            elif rgb is None and estado == "error":
                self.lbl_video.configure(image="", text=self.t("live_error"))
            if estado == "connected":
                self.pill_cam.configure(text=self.t("live_on"), bg="#20A464", fg="#FFFFFF")
                self.pill_cam.place(x=16, y=16)
            elif estado == "fallback":
                self.pill_cam.configure(text=self.t("live_rec"), bg="#F6AA16", fg="#2B2F33")
                self.pill_cam.place(x=16, y=16)
            else:
                self.pill_cam.place_forget()
            self._job_vista = self.app.after(30, self._pintar_camara)
        except tk.TclError:
            pass

    def _bucle_eventos(self):
        """Recoge los avistamientos confirmados por el motor y los muestra."""
        try:
            while True:
                self._nuevo_avistamiento(self.motor.eventos.get_nowait())
        except queue.Empty:
            pass
        except Exception as error:
            print(f"[ERROR] Al mostrar el avistamiento: {error}")
        self.app.after(400, self._bucle_eventos)

    def _nuevo_avistamiento(self, ev):
        if self.vista != "envivo" or self.tarjeta_cam is None:
            return
        ave = self.ave_por_id(ev.get("id_ave"))
        nombre = ave["nombre"] if ave else ev["clase"]
        foto = None
        if cv2 is not None and ev.get("imagen") is not None:
            rgb = cv2.cvtColor(ev["imagen"], cv2.COLOR_BGR2RGB)
            foto = ImageTk.PhotoImage(ImageOps.fit(Image.fromarray(rgb), (150, 112), Image.LANCZOS))
        elif ave:
            foto = self.foto(ave["imagen"], 150, 112)
        if foto:
            self.cam_foto.configure(image=foto)
            self.cam_foto.image = foto
        self.cam_nombre.configure(text=nombre)
        self.cam_hora.configure(text=f"🕒 {hora12(ev['momento'])}")
        self.tarjeta_cam.place(relx=1.0, rely=1.0, x=-18, y=-18, anchor="se")
        self.tarjeta_cam.lift()
        if self._job_tarjeta:
            self.app.after_cancel(self._job_tarjeta)
        self._job_tarjeta = self.app.after(8000, self._ocultar_tarjeta)
        self.hablar(f"{self.t('voz_nuevo')} {nombre}")

    def _ocultar_tarjeta(self):
        try:
            if self.tarjeta_cam is not None:
                self.tarjeta_cam.place_forget()
        except tk.TclError:
            pass

    def cerrar_app(self):
        self.motor.detener()
        self.narrador.cerrar()
        self.app.destroy()

    # ---------- configuración ----------
    def vista_config(self):
        p = self.p
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=24)
        pagina.pack(fill="both", expand=True)
        tk.Label(pagina, text=self.t("settings_title"), bg=p["BG"], fg=p["TEXT"],
                 font=self.f(22, titulo=True)).pack(anchor="w", pady=(0, 18))
        opciones = [("👁  " + self.t("accessibility"), "config_accesibilidad"),
                    ("🎨  " + self.t("appearance"), "config_apariencia")]
        for texto, destino in opciones:
            self.boton(pagina, texto, lambda d=destino: self.ir(d), "primario", tam=14,
                       anchor="w", pady=18).pack(fill="x", pady=7)
        self.boton(pagina, "🔒  " + self.t("admin_panel"), lambda: self.ir("admin_login"), "suave",
                   tam=10).pack(anchor="e", pady=(30, 0))

    def caja_config(self, titulo):
        p = self.p
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=20)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back"), lambda: self.ir("config"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))
        caja = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=28, pady=22)
        caja.pack(fill="x")
        tk.Label(caja, text=titulo, bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(anchor="w", pady=(0, 10))
        return caja

    def etiqueta(self, caja, texto):
        tk.Label(caja, text=texto, bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(11, True)).pack(anchor="w", pady=(14, 6))

    def selector(self, parent, variable, opciones, comando):
        """Botones de opción grandes (para pantalla táctil)."""
        p = self.p
        fila = tk.Frame(parent, bg=p["SURFACE"])
        fila.pack(anchor="w")
        for valor, texto in opciones:
            sel = variable.get() == valor
            self.boton(fila, texto, lambda v=valor: (variable.set(v), comando()),
                       "primario" if sel else "suave", tam=11).pack(side="left", padx=(0, 8))

    def interruptor(self, parent, texto, variable, comando, descripcion=None):
        p = self.p
        fila = tk.Frame(parent, bg=p["SURFACE"])
        fila.pack(fill="x", pady=10)
        textos = tk.Frame(fila, bg=p["SURFACE"])
        textos.pack(side="left", fill="x", expand=True)
        tk.Label(textos, text=texto, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(12, True),
                 anchor="w").pack(anchor="w")
        if descripcion:
            tk.Label(textos, text=descripcion, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                     anchor="w", justify="left", wraplength=480).pack(anchor="w")
        activo = variable.get()

        def alternar():
            variable.set(not variable.get())
            comando()

        self.boton(fila, self.t("on") if activo else self.t("off"), alternar,
                   "primario" if activo else "suave", tam=11, width=6).pack(side="right")

    def vista_config_accesibilidad(self):
        caja = self.caja_config("👁  " + self.t("accessibility"))
        self.etiqueta(caja, "🌐  " + self.t("lang_note"))
        self.selector(caja, self.v_lang, tuple(IDIOMAS.items()), self.cambiar_config)
        self.etiqueta(caja, self.t("text_size"))
        self.selector(caja, self.v_escala,
                      (("1.0", self.t("normal")), ("1.25", self.t("large")), ("1.5", self.t("xlarge"))),
                      self.cambiar_config)
        self.interruptor(caja, self.t("contrast"), self.v_contraste, self.cambiar_config,
                         self.t("contrast_d"))
        self.interruptor(caja, self.t("narration"), self.v_narrar, self.cambiar_config,
                         self.t("narration_d"))
        self.boton(caja, self.t("test_voice"), lambda: self.hablar(self.t("test_voice_text"), True),
                   "suave", tam=10).pack(anchor="w", pady=(0, 6))
        self.interruptor(caja, self.t("subtitles"), self.v_subs, self.cambiar_config,
                         self.t("subtitles_d"))

    def vista_config_apariencia(self):
        caja = self.caja_config("🎨  " + self.t("appearance"))
        self.etiqueta(caja, self.t("theme"))
        self.selector(caja, self.v_tema,
                      (("claro", "☀  " + self.t("light")), ("oscuro", "🌙  " + self.t("dark"))),
                      self.cambiar_config)
        if self.contraste:
            tk.Label(caja, text=self.t("theme_note"), bg=self.p["SURFACE"], fg=self.p["MUTED"],
                     font=self.f(10)).pack(anchor="w", pady=(10, 0))
        self.boton(caja, self.t("reset"), self.restablecer, "suave", tam=10).pack(anchor="e", pady=(20, 0))

    def vista_config_idioma(self):
        caja = self.caja_config("🌐  " + self.t("language"))
        self.selector(caja, self.v_lang, tuple(IDIOMAS.items()), self.cambiar_config)

    def cambiar_config(self):
        global HORA24
        nuevo = self.v_lang.get()
        if nuevo != self.lang:
            self.lang = nuevo
            HORA24 = nuevo == "es"
            aplicar_idioma_catalogo(nuevo)
            self.trivia = None
            self.narrador.callar()
        self.lang = nuevo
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

    # ---------- panel de administrador ----------
    def vista_admin_login(self):
        p = self.p
        caja = tk.Frame(self.contenido, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=44, pady=32)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(caja, text="🔒  " + self.t("admin_title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(pady=(0, 16))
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
                self.toast_msg("✖ " + self.t("login_error"), 3000)

        self.boton(caja, self.t("login"), ingresar, "primario").pack(fill="x")
        e_pass.bind("<Return>", ingresar)
        e_user.bind("<Return>", ingresar)
        e_user.focus_set()

    def vista_admin_aves(self):
        p = self.p

        def crear(parent, ave, w, h):
            sub = self.t("active") if ave["estado"] == ESTADO_ACTIVA else self.t("inactive")
            return self.tarjeta_ave(parent, ave, w, h, lambda a=ave: self.ir("admin_edit", a), sub=sub)

        extra, _ = self._pagina_con_grilla(AVES, crear, self.t("admin_birds").upper(),
                                           self.t("detection_help"))
        fila = tk.Frame(extra, bg=p["BG"])
        fila.pack(fill="x", pady=(14, 0))
        self.boton(fila, self.t("detection"), lambda: self.ir("admin_avanzada"), "primario",
                   tam=10).pack(side="left")
        self.boton(fila, self.t("exit_admin"), lambda: self.ir("config"), "suave",
                   tam=10).pack(side="left", padx=8)

    def vista_admin_avanzada(self):
        """Configuración avanzada de detección: solo para el personal."""
        caja = self.caja_config("⚙  " + self.t("detection"))
        tk.Label(caja, text=self.t("detection_help"), bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        self.etiqueta(caja, self.t("conf"))
        fila = tk.Frame(caja, bg=self.p["SURFACE"])
        fila.pack(fill="x")
        lbl = tk.Label(fila, text=f"{self.v_umbral.get():.2f}", bg=self.p["SURFACE"],
                       fg=self.p["TEXT"], font=self.f(11, True), width=5)
        lbl.pack(side="right")
        ttk.Scale(fila, from_=0.3, to=0.95, variable=self.v_umbral,
                  command=lambda v: lbl.configure(text=f"{float(v):.2f}")).pack(side="left", fill="x", expand=True)
        self.etiqueta(caja, self.t("cam_url"))
        ttk.Entry(caja, textvariable=self.v_url).pack(fill="x")
        self.etiqueta(caja, self.t("reg_interval"))
        ttk.Spinbox(caja, from_=1, to=120, textvariable=self.v_intervalo, width=6).pack(anchor="w")
        self.boton(caja, self.t("apply"), self.aplicar_avanzada, "primario",
                   tam=11).pack(anchor="e", pady=(18, 0))
        self.boton(caja, self.t("back"), lambda: self.ir("admin_aves"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 0))

    def aplicar_avanzada(self):
        self.umbral = round(self.v_umbral.get(), 2)
        self.url_camara = self.v_url.get().strip() or URL_CAMARA
        try:
            self.intervalo_registro = max(1, int(self.v_intervalo.get()))
        except (tk.TclError, ValueError):
            pass
        # El motor aplica los cambios en caliente (si cambia la URL se reconecta solo).
        self.motor.configurar(url=self.url_camara, umbral=self.umbral, espera=self.intervalo_registro)
        self.toast_msg("✔ " + self.t("applied"), 2500)

    def vista_admin_edit(self):
        p, ave = self.p, self.ave_actual
        cont = self._scroll()
        c = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=20)
        c.pack(fill="both", expand=True)
        c.columnconfigure(0, weight=1)
        c.columnconfigure(1, weight=2)
        self.boton(c, self.t("back"), lambda: self.ir("admin_aves"), "suave",
                   tam=10).grid(row=0, column=0, sticky="w")
        tk.Label(c, text=f"{self.t('editing')} {ave['nombre']}", bg=p["BG"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).grid(row=0, column=1, sticky="w", pady=(0, 12))

        # Columna izquierda: vista previa + botón Editar
        izq = tk.Frame(c, bg=p["BG"])
        izq.grid(row=1, column=0, sticky="n", padx=(0, 20))
        prev = tk.Frame(izq, bg=p["PLACEHOLDER"], highlightthickness=1, highlightbackground=p["BORDER"],
                        width=280, height=200)
        prev.pack()
        prev.pack_propagate(False)
        foto = self.foto(ave["imagen"], 270, 190)
        if foto:
            lbl = tk.Label(prev, image=foto, bg=p["PLACEHOLDER"])
            lbl.image = foto
            lbl.pack(expand=True)
        else:
            tk.Label(prev, text="🖼", bg=p["PLACEHOLDER"], fg=p["MUTED"], font=self.f(36)).pack(expand=True)
        btn = self.boton(izq, self.t("edit"), None, "primario")
        btn.pack(pady=16, fill="x")

        # Columna derecha: campos
        der = tk.Frame(c, bg=p["BG"])
        der.grid(row=1, column=1, sticky="new")
        der.columnconfigure(1, weight=1)

        v_nombre = tk.StringVar(value=ave["nombre"])
        v_estado = tk.StringVar(value=self.t("active" if ave["estado"] == ESTADO_ACTIVA else "inactive"))
        v_imagen = tk.StringVar(value=ave["imagen"])
        v_audio = tk.StringVar(value=ave["audio"])

        def fila(i, clave):
            tk.Label(der, text=self.t(clave), bg=p["BG"], fg=p["TEXT"], font=self.f(10, True)
                     ).grid(row=i, column=0, sticky="nw", pady=8, padx=(0, 14))

        fila(0, "name")
        e_nombre = ttk.Entry(der, textvariable=v_nombre)
        e_nombre.grid(row=0, column=1, columnspan=2, sticky="ew", pady=8)

        fila(1, "description")
        t_desc = tk.Text(der, height=5, wrap="word", font=self.f(10), bg=p["SURFACE"], fg=p["TEXT"],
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
        b_img = self.boton(der, self.t("choose"), lambda: examinar(
            v_imagen, [("Images", "*.png *.jpg *.jpeg *.gif *.webp")]), "suave", tam=10)
        b_img.grid(row=3, column=2, padx=(8, 0))

        fila(4, "audio")
        e_aud = ttk.Entry(der, textvariable=v_audio)
        e_aud.grid(row=4, column=1, sticky="ew", pady=8)
        b_aud = self.boton(der, self.t("choose"), lambda: examinar(
            v_audio, [("Audio", "*.wav *.mp3 *.ogg")]), "suave", tam=10)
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
            ave["nombre"] = v_nombre.get().strip() or ave["nombre"]
            ave["descripcion"] = t_desc.get("1.0", "end").strip()
            ave["editado"] = True
            ave["estado"] = ESTADO_ACTIVA if v_estado.get() == self.t("active") else "inactiva"
            ave["imagen"] = v_imagen.get().strip()
            ave["audio"] = v_audio.get().strip()
            self._imgs.clear()
            self.toast_msg("✔ " + self.t("saved"), 2500)
            self.construir()

        def alternar():
            if str(e_nombre.cget("state")) == "readonly":
                editable(True)
                btn.configure(text=self.t("save"), bg=p["OK"], fg=p["ON_OK"])
            else:
                guardar()

        btn.configure(command=alternar)
        editable(False)

    def run(self):
        self.app.mainloop()


if __name__ == "__main__":
    PanelAves().run()
