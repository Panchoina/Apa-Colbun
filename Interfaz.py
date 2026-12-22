# =====================================================================
# Interfaz.py — Centro de Avistamiento de Aves, Parque Angostura.
#
# Punto de entrada de la aplicación:   python Interfaz.py
#                 en el equipo táctil:   python Interfaz.py --kiosco   (ver KIOSCO.md)
#
# Es el programa del PC CLIENTE (la pantalla del visitante). Aquí NO se detecta nada:
# YOLO y best.pt están en el PC servidor (carpeta servidor/, Detector.py). Los
# avistamientos llegan por la base de datos (Componentes/Receptor.py).
#
# Aquí está el "núcleo" de la clase PanelAves: crea la ventana, guarda el estado
# (idioma, tema, vista actual…), navega entre pantallas y coordina los hilos.
# Cada pantalla vive en su propio archivo dentro de la carpeta Vistas/ y se suma
# a PanelAves como una "parte" de la clase (herencia múltiple / mixins).
#
# Estructura del proyecto:
#   Config.py              rutas y valores ajustables (cámara, carrusel…)
#   Estilo.py              colores, fuentes y temas según el Manual de Marca Colbún
#   Idiomas/               textos de la interfaz en español e inglés
#   Vistas/                cada pantalla (inicio, ficha, trivia, cámara, configuración, admin)
#   Componentes/           piezas reutilizables (scroll, carrusel, reproductor, video en vivo, voz)
#   Negocio/               datos: base de datos, usuarios, catálogo de aves, historial, traducción
# =====================================================================
import queue
import threading
import time
import tkinter as tk

import ttkbootstrap as ttk
import pygame
from PIL import Image

import Estilo
import Idiomas
from Config import (VOZ_INICIAL, ALTO_INICIAL, ALTO_MINIMO, ANCHO_COMPACTO, ANCHO_INICIAL, ANCHO_MINIMO,
                    CARPETA_FUENTES, INTERVALO_REGISTRO, MODO_KIOSCO, REVISION_AVISTAMIENTOS_S,
                    UMBRAL_CONFIANZA, URL_CAMARA, VIDEO_RESPALDO, obtener_ruta_sonido)
from Componentes import Kiosco                          # bloqueo de atajos y gestos de Windows
from Componentes.Narrador import Narrador               # voz de la aplicación (accesibilidad)
from Componentes.Receptor import ReceptorAvistamientos  # avistamientos que detectó el servidor
from Componentes.VideoEnVivo import MotorVideo          # video de la cámara (sin YOLO)
from Componentes.Reproductor import precargar_duraciones
from Componentes.Widgets import Desplazable
from Negocio import Historial, Textos
from Negocio.Aves import AVES, cargar_catalogo, reemplazar_catalogo
# Pantallas (cada una en su archivo de Vistas/)
from Vistas.Admin import VistaAdmin
from Vistas.AvesHoy import VistaAvesHoy
from Vistas.Configuracion import VistaConfiguracion
from Vistas.Detalle import VistaDetalle
from Vistas.Diseno import Diseno
from Vistas.EnVivo import VistaEnVivo
from Vistas.Inicio import VistaInicio
from Vistas.Narracion import Narracion
from Vistas.Pasaporte import Pasaporte
from Vistas.Trivia import VistaTrivia

# ---------- Sistema de audio (para los cantos de las aves) ----------
try:
    pygame.mixer.init()
    print("[OK] Sistema de audio inicializado")
except pygame.error as e:
    print(f"[ERROR] No se pudo inicializar el audio: {e}")


class PanelAves(Diseno, Narracion, Pasaporte, VistaInicio, VistaDetalle, VistaTrivia, VistaAvesHoy,
                VistaEnVivo, VistaConfiguracion, VistaAdmin):
    """Aplicación completa. Los métodos de cada pantalla vienen de las clases de Vistas/."""

    # =================================================================
    # Arranque
    # =================================================================
    def __init__(self):
        Estilo.cargar_fuentes(CARPETA_FUENTES)

        # ---------- Preferencias del visitante ----------
        self.lang, self.escala, self.tema = Idiomas.IDIOMA_INICIAL, 1.0, "claro"
        self.contraste = self.narrar = self.subtitulos = False
        self.voz = VOZ_INICIAL              # voz del narrador: "mujer" u "hombre"

        # ---------- Estado de la navegación ----------
        self.vista, self.ave_actual, self.admin = "inicio", None, False
        self.usuario = None                 # quién ingresó al panel: {"id", "nombre", "rol"}
        self.trivia = None                  # progreso de la trivia en curso
        self.periodo_aves = "hoy"           # filtro de "Aves de hoy": hoy, semana, mes o anio
        self._compacto = False              # True con ventana angosta o texto grande

        # ---------- Cachés (para no recalcular imágenes ni fuentes) ----------
        self._tema = None
        self._imgs = {}                     # (ruta, ancho, alto) -> PhotoImage listo
        self._originales = {}               # ruta -> imagen original ya decodificada
        self._fuentes_tk = {}
        self._degradados = {}
        self._logo = None

        # ---------- Tareas programadas con after() (se cancelan al cambiar de vista) ----------
        self._job_vista = self._job_ancho = self._job_toast = None
        self._job_voz = self._ultimo_voz = None
        self._job_tarjeta = self._job_resize = None
        self._silencio_hasta = 0.0

        # ---------- Elementos de la vista actual ----------
        self._carrusel = None
        self._desplazable = None
        self._n_historial = 0
        self._tarjetas_creadas = 0          # orden de aparición de las tarjetas (animación)

        # ---------- Pasaporte de aves (ver Vistas/Pasaporte.py) ----------
        self.sellos = set()                 # ids de las aves cuyo sello ganó el visitante actual
        self._sellos_mostrados = 0          # para animar la barra solo cuando cambia
        self._ultima_actividad = time.monotonic()

        # ---------- Ventana de la cámara en vivo (ver Vistas/EnVivo.py) ----------
        self._ventana_cam = None            # la segunda ventana, si está abierta
        self._job_cam = None                # repintado del video
        self.tarjeta_cam = None             # tarjeta de "nuevo avistamiento"

        # ---------- Comunicación con los hilos ----------
        self._tareas = queue.Queue()        # trabajo que los hilos dejan para la interfaz
        self._form_cambiado = None          # función que dice si hay una edición sin guardar
        self._firma_catalogo = None         # para detectar ediciones hechas desde otro PC
        self._version_local = 0             # sube con cada edición hecha en ESTE PC (ver _vigilar_catalogo)

        # ---------- Detección (el personal la cambia desde el panel) ----------
        self.url_camara, self.umbral = URL_CAMARA, UMBRAL_CONFIANZA
        self.intervalo_registro = INTERVALO_REGISTRO

        # ---------- Ventana principal, centrada en la pantalla ----------
        self.app = ttk.Window(themename="litera")
        self.app.title("Angostura Park · Bird Watching Center")
        self.app.minsize(ANCHO_MINIMO, ALTO_MINIMO)
        w, h = ANCHO_INICIAL, ALTO_INICIAL
        x = max(0, (self.app.winfo_screenwidth() - w) // 2)
        y = max(0, (self.app.winfo_screenheight() - h) // 2 - 20)
        self.app.geometry(f"{w}x{h}+{x}+{y}")
        self.app.protocol("WM_DELETE_WINDOW", self._pedir_cierre)
        self.bloqueo = None                 # bloqueo de atajos (solo en modo kiosco)
        self.pantalla_camara = None         # segunda pantalla, si hay (solo en modo kiosco)
        self._pantallas = None              # pantallas conectadas, para notar si cambian
        self._fondo_cam = None              # fondo de la segunda pantalla sin la cámara
        if MODO_KIOSCO:
            self._activar_kiosco()

        self.temas = Estilo.registrar_temas(self.app.style)
        self.fuentes = Estilo.elegir_fuentes()
        self.narrador = Narrador(voz=self.voz)

        # ---------- Variables de la configuración (persisten entre vistas) ----------
        self.v_lang = tk.StringVar(value=self.lang)
        self.v_escala = tk.StringVar(value=str(self.escala))
        self.v_tema = tk.StringVar(value=self.tema)
        self.v_contraste = tk.BooleanVar(value=self.contraste)
        self.v_narrar = tk.BooleanVar(value=self.narrar)
        self.v_subs = tk.BooleanVar(value=self.subtitulos)
        self.v_voz = tk.StringVar(value=self.voz)

        self.root = tk.Frame(self.app)
        self.root.pack(fill="both", expand=True)
        # Aviso temporal (subtítulos y mensajes) que flota sobre la pantalla
        self.toast = tk.Label(self.app, padx=18, pady=10)

        self.aplicar_tema()
        self.construir()

        # ---------- Atajos y eventos globales ----------
        # F11 pantalla completa, Esc para salir de ella
        # (en modo kiosco no existen: la app se queda siempre en pantalla completa)
        if not MODO_KIOSCO:
            self.app.bind("<F11>", lambda e: self.app.attributes(
                "-fullscreen", not bool(self.app.attributes("-fullscreen"))))
            self.app.bind("<Escape>", lambda e: self.app.attributes("-fullscreen", False))
        self.app.bind_all("<MouseWheel>", self._rueda)                  # scroll suave
        self.app.bind_all("<Enter>", self._voz_entrar, add="+")         # narrador al pasar el mouse
        self.app.bind_all("<Button-1>", self._voz_click, add="+")       # narrador al presionar
        self.app.bind("<Configure>", self._al_redimensionar)
        # Cualquier toque, movimiento o tecla cuenta como actividad (reinicio por inactividad)
        for evento in ("<Any-ButtonPress>", "<Motion>", "<Key>"):
            self.app.bind_all(evento, self.registrar_actividad, add="+")

        # ---------- Video en vivo y avistamientos ----------
        # La detección la hace el PC servidor (Detector.py). Aquí:
        #   * self.motor solo muestra el video de la cámara en la ventana "en vivo"
        #     (y únicamente mientras esa ventana está abierta);
        #   * self.receptor revisa la base cada pocos segundos y deja cada avistamiento
        #     nuevo en self.motor.eventos, donde lo recoge _bucle_eventos().
        self.motor = MotorVideo(
            url=self.url_camara, video_respaldo=VIDEO_RESPALDO, umbral=self.umbral,
            espera_siguiente_votacion=self.intervalo_registro)
        Historial.precargar()
        self.motor.iniciar()
        self.receptor = ReceptorAvistamientos(self.motor.eventos, REVISION_AVISTAMIENTOS_S)
        self.receptor.iniciar()

        # ---------- Tareas periódicas ----------
        self.app.after(400, self._bucle_eventos)        # avistamientos nuevos y resultados de hilos
        self.app.after(600, self._precargar)            # fotos y sonidos en segundo plano
        self.app.after(5000, self._vigilar_catalogo)    # ediciones hechas desde otro PC
        self.app.after(15000, self._vigilar_inactividad)  # nuevo visitante tras un rato sin uso
        # La ventana de la cámara en vivo se abre al iniciar (en modo kiosco, al tocar su botón o
        # siempre en la segunda pantalla: ver _ubicar_pantallas). No está en el menú: si se cierra,
        # se vuelve a abrir desde Configuración ("Cámara en vivo")
        if not MODO_KIOSCO:
            self.app.after(1500, self.abrir_camara)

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
                        im.draft("RGB", (1120, 840))        # JPEG: decodifica a menor tamaño
                        self._originales[real] = im.convert("RGB")
                    except Exception:
                        pass
            precargar_duraciones(sonidos)

        threading.Thread(target=trabajo, daemon=True).start()

    # =================================================================
    # Utilidades
    # =================================================================
    def t(self, clave):
        """Texto de la interfaz en el idioma actual (ver carpeta Idiomas/)."""
        return Idiomas.TEXTOS[self.lang][clave]

    def hora(self, momento):
        """Hora de un datetime en el formato del idioma (14:05 / 2:05 PM)."""
        return Idiomas.formato_hora(momento, self.lang)

    def hora_redonda(self, hora):
        """Hora en punto (14:00 / 2 PM) a partir de un número 0-23."""
        return Idiomas.formato_hora_redonda(hora, self.lang)

    def f(self, size, bold=False, titulo=False, italic=False):
        """Fuente lista para Tkinter, escalada según el tamaño de texto elegido."""
        familia = self.fuentes["texto"]
        estilo = []
        if titulo and self.fuentes["titulo"]:
            familia = self.fuentes["titulo"]            # Montserrat Extra Bold si está instalada
        elif bold or titulo:
            estilo.append("bold")
        if italic:
            estilo.append("italic")
        tam = max(7, int(size * self.escala))
        return (familia, tam, " ".join(estilo)) if estilo else (familia, tam)

    def ave_por_id(self, id_ave):
        return next((a for a in AVES if a["id"] == id_ave), None)

    def aplicar_tema(self):
        """Aplica la paleta elegida (normal, oscuro o alto contraste)."""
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

    # =================================================================
    # Desplazamiento (scroll) suave
    # =================================================================
    def _scroll(self, parent=None):
        """Crea el contenedor con scroll de la vista actual (dentro de `parent`, o del
        contenido de la pantalla) y lo devuelve."""
        p = self.p
        cont = Desplazable(parent or self.contenido, p["BG"], Estilo.mezclar(p["BORDER"], p["MUTED"], 0.35),
                           p["ACCENT"])
        cont.pack(fill="both", expand=True)
        self._desplazable = cont
        return cont

    def _rueda(self, e):
        """La rueda del mouse mueve un "destino" y la vista lo alcanza con una animación."""
        d = self._desplazable
        try:
            if d is None or not d.winfo_exists():
                return
            total, vista = d.medidas()
            if total <= vista:
                return                                  # todo cabe en pantalla: no hay scroll
            base = d.destino if d.destino is not None else d.y
            paso = -(e.delta / 120.0) * 80              # 80 px por "clic" de la rueda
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
            if abs(falta) < 1.5:                        # llegó: se deja exacto y se termina
                d.mover_a(destino)
                d.destino, d.job = None, None
                return
            # avanza un 30 % de lo que falta (mínimo 1 px) → frena suave al llegar
            avance = falta * 0.3
            if abs(avance) < 1:
                avance = 1 if falta > 0 else -1
            d.mover_a(d.y + avance)
            d.update_idletasks()
            d.job = self.app.after(15, lambda: self._animar_scroll(d))     # ~60 cuadros por segundo
        except tk.TclError:
            d.job = None

    def _al_redimensionar(self, e):
        """Si la ventana pasa a ser angosta (o deja de serlo) se rearma la pantalla."""
        if e.widget is not self.app:
            return
        compacto = e.width < ANCHO_COMPACTO or self.escala > 1.25
        if compacto != self._compacto:
            if self._job_resize:
                self.app.after_cancel(self._job_resize)
            self._job_resize = self.app.after(150, self.construir)

    # =================================================================
    # Navegación entre pantallas
    # =================================================================
    def ir(self, vista, ave=None):
        """Cambia de pantalla. `vista` es el nombre de un método vista_<nombre>."""
        if self.vista == "admin_edit" and not self._puede_salir():
            return                                      # hay cambios sin guardar y el personal canceló
        if not vista.startswith("admin"):
            self.admin, self.usuario = False, None      # salir del panel cierra la sesión del personal
        elif vista != "admin_login" and not self.admin:
            vista = "admin_login"
        # "Aves de hoy" siempre abre en el filtro "Hoy" (salvo al volver desde la ficha de un ave)
        if vista == "historial" and self.vista not in ("historial", "ave"):
            self.periodo_aves = "hoy"
        self.vista, self.ave_actual = vista, ave
        if vista == "trivia":
            self.trivia = None
        self.construir()
        self.anunciar()

    def construir(self):
        """Arma la pantalla actual desde cero (encabezado + franja + contenido)."""
        self._cancelar_jobs()
        self._compacto = self.app.winfo_width() < ANCHO_COMPACTO or self.escala > 1.25
        viejo = self.root
        self.root = tk.Frame(self.app, bg=self.p["BG"])   # se arma sin mostrarse (sin parpadeos)
        # El panel del personal tiene su propio encabezado (gris grafito + aviso naranja)
        # para que nunca se confunda con la app del visitante
        if self.vista.startswith("admin"):
            self.header_admin()
        else:
            self.header()
            self.franja()
        self.contenido = tk.Frame(self.root, bg=self.p["BG"])
        self.contenido.pack(fill="both", expand=True)
        self._desplazable = None
        getattr(self, "vista_" + self.vista)()          # por ejemplo vista_inicio()
        self.root.pack(fill="both", expand=True)
        viejo.destroy()

    def _cancelar_jobs(self):
        """Cancela las tareas con after() de la pantalla anterior (carrusel, refrescos…)."""
        # (La ventana de la cámara tiene sus propias tareas y no se toca al navegar)
        for nombre in ("_job_vista", "_job_ancho"):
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

    # =================================================================
    # Hilos ↔ interfaz
    # =================================================================
    # Tkinter solo se puede usar desde el hilo principal. Los hilos (cámara, base de
    # datos, traductor) dejan su resultado en una cola y este bucle lo aplica.
    def _bucle_eventos(self):
        # 1) Avistamientos confirmados por el motor de detección
        try:
            while True:
                self._nuevo_avistamiento(self.motor.eventos.get_nowait())
        except queue.Empty:
            pass
        except Exception as error:
            print(f"[ERROR] Al mostrar el avistamiento: {error}")
        # 2) Resultados de otros hilos (guardar, traducir, recargar catálogo)
        try:
            while True:
                self._tareas.get_nowait()()
        except queue.Empty:
            pass
        except Exception as error:
            print(f"[ERROR] En una tarea de la interfaz: {error}")
        self.app.after(150, self._bucle_eventos)

    def en_interfaz(self, funcion):
        """Desde cualquier hilo: pide que `funcion` se ejecute en el hilo de la interfaz."""
        self._tareas.put(funcion)

    def _vigilar_catalogo(self):
        """Cada 2 minutos revisa (en segundo plano) si alguien editó un ave desde otro PC
        y, si es así, recarga el catálogo sin reiniciar la aplicación."""
        lang = self.lang
        version = self._version_local

        def trabajo():
            try:
                firma = Textos.firma()
            except Exception:
                return                                 # sin base de datos: no hay nada que revisar
            if self._firma_catalogo is None:           # primera revisión: solo se recuerda
                self._firma_catalogo = firma
                return
            if firma == self._firma_catalogo:
                return
            nuevo = cargar_catalogo(lang)

            def aplicar():
                # Si mientras se leía la base el personal guardó o restableció algo aquí,
                # lo leído puede estar desactualizado: se descarta y se reintenta después
                if self.vista == "admin_edit" or lang != self.lang or version != self._version_local:
                    return                             # se reintenta en la próxima revisión
                self._firma_catalogo = firma
                reemplazar_catalogo(nuevo)
                print("[INFO] Catálogo actualizado desde la base de datos")
                if self.vista in ("inicio", "admin_aves"):
                    self.construir()

            self.en_interfaz(aplicar)

        threading.Thread(target=trabajo, daemon=True).start()
        self.app.after(120000, self._vigilar_catalogo)

    # =================================================================
    # Modo kiosco (python Interfaz.py --kiosco)
    # =================================================================
    def _activar_kiosco(self):
        """Pantalla completa, siempre delante y sin atajos ni gestos para salir."""
        self.ajustes_pantallas = Kiosco.leer_ajustes()
        self.kiosco_ventana(self.app)
        self.bloqueo = Kiosco.BloqueoTeclado()
        self.bloqueo.iniciar()
        self.app.bind_all("<ButtonRelease-1>", self._tocar_campo, add="+")   # teclado del panel
        self.app.after(300, self._vigilar_kiosco)

    def kiosco_ventana(self, ventana, pantalla=None):
        """Deja una ventana en pantalla completa, sobre las demás y sin gestos de borde.
        `pantalla`: en cuál (ver Kiosco.pantallas); sin ella, en la principal."""
        if pantalla is None or pantalla[4]:
            if ventana.overrideredirect():
                ventana.overrideredirect(False)
            ventana.attributes("-fullscreen", True)
        else:
            # "-fullscreen" de Tkinter siempre usa la pantalla principal: en otra se pone una
            # ventana sin bordes del tamaño exacto de esa pantalla
            x, y, ancho, alto, _ = pantalla
            if ventana.attributes("-fullscreen"):
                ventana.attributes("-fullscreen", False)
            ventana.overrideredirect(True)
            ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
        ventana.attributes("-topmost", True)
        Kiosco.sin_gestos_de_borde(ventana)

    def _ubicar_pantallas(self):
        """Reparte las ventanas según las pantallas conectadas. Con dos: la app en una y, en la
        otra, la cámara (o un fondo con el logo mientras no se ve la cámara). Se llama al
        iniciar, al conectar o desconectar una pantalla y al cambiar los ajustes."""
        self._pantallas = Kiosco.pantallas()
        self._pantalla_app, self.pantalla_camara = Kiosco.repartir(
            self._pantallas, self.ajustes_pantallas["intercambiar"])
        abierta = self.camara_abierta()
        if abierta:
            self.cerrar_camara()
        if self._fondo_cam is not None:
            self._fondo_cam.destroy()
            self._fondo_cam = None
        self.kiosco_ventana(self.app, self._pantalla_app)
        if self.pantalla_camara:
            fondo = self._fondo_cam = tk.Toplevel(self.app, bg=self.p["VIDEO"])
            fondo.protocol("WM_DELETE_WINDOW", lambda: None)
            logo = self._cargar_logo()
            if logo:
                etiqueta = tk.Label(fondo, image=logo, bg=self.p["VIDEO"])
                etiqueta.image = logo
                etiqueta.place(relx=0.5, rely=0.5, anchor="center")
            self.kiosco_ventana(fondo, self.pantalla_camara)
            if abierta or self.ajustes_pantallas["camara_siempre"]:
                self.abrir_camara(automatica=True)
        self.app.lift()
        self.app.focus_force()
        self._mostrar_n_pantallas()

    def _vigilar_kiosco(self):
        """Cada segundo: acomoda las ventanas si se conectó o desconectó una pantalla y, si algo
        logró minimizar o tapar la app, la vuelve a poner delante."""
        try:
            if Kiosco.pantallas() != self._pantallas:
                self._ubicar_pantallas()
            # La ventana que usa el visitante. Con dos pantallas es siempre la app: la cámara
            # está en la otra y nunca le quita el lugar
            una_sola = self.pantalla_camara is None and self.camara_abierta()
            ventana = self._ventana_cam if una_sola else self.app
            if ventana.state() in ("iconic", "withdrawn") or not Kiosco.en_primer_plano():
                if self.pantalla_camara:
                    self._fondo_cam.lift()
                    if self.camara_abierta():
                        self._ventana_cam.lift()
                ventana.deiconify()
                self.kiosco_ventana(ventana, self._pantalla_app)
                ventana.lift()
                ventana.focus_force()
        except tk.TclError as error:
            print(f"[AVISO] Modo kiosco: {error}")
        self.app.after(1000, self._vigilar_kiosco)

    # =================================================================
    # Cierre
    # =================================================================
    def _pedir_cierre(self):
        """La X de la ventana o Alt+F4. En modo kiosco se ignora: la app solo se cierra
        desde el panel del personal ("Cerrar aplicación")."""
        if not MODO_KIOSCO:
            self.cerrar_app()

    def cerrar_app(self):
        if self.bloqueo:
            self.bloqueo.detener()
        self.cerrar_camara()
        self.receptor.detener()
        self.motor.detener()
        self.narrador.cerrar()
        self.app.destroy()

    def run(self):
        self.app.mainloop()


if __name__ == "__main__":
    PanelAves().run()
