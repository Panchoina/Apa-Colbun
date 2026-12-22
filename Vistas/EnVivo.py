# =====================================================================
# Vistas/EnVivo.py — cámara en vivo, en una ventana aparte.
#
# El botón "Cámara en vivo" del menú abre una SEGUNDA ventana con el video; la
# ventana principal sigue igual (se puede seguir navegando). Si ya está abierta,
# el botón solo la trae al frente. Al cerrarla, el motor vuelve a analizar despacio.
#
# Contiene: abrir/cerrar la ventana, pintar el video (limpio, sin recuadros), la
# tarjeta no invasiva de "nuevo avistamiento", el desvanecimiento de los avisos
# (se ven 10 s y se esfuman) y la espiral de Colbún arriba a la derecha, que es también el
# botón "oculto" de pantalla completa (al tocarlo entra o sale de pantalla completa).
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la aplicación, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import os
import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageTk

import Estilo
from Componentes import Efectos
from Config import ALTO_CAMARA, ANCHO_CAMARA, MODO_KIOSCO, RUTA_ICONO_LOGO

try:
    import cv2
except ImportError:
    cv2 = None

# Colores de la "píldora" que indica el origen del video
COLOR_EN_VIVO = ("#20A464", "#FFFFFF")      # verde: cámara IP conectada
COLOR_GRABADO = ("#F6AA16", "#2B2F33")      # ámbar: video grabado del servidor (falta la cámara)
COLOR_SIN_SERVIDOR = ("#D64545", "#FFFFFF") # rojo: video grabado de este PC (falta el servidor)
COLOR_TACHADO = "#D21F1F"                   # raya roja sobre el ícono de la cámara


def icono_tachado(tipo, tam, color, fondo, raya):
    """Ícono de una cámara o un PC, tachado con una raya (dibujado a 4x y achicado
    para que los bordes queden suaves). `tipo`: "camara" | "pc"."""
    k = 4
    lado = tam * k
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = lado / 32                                   # se dibuja en una grilla de 32 x 32

    def r(x1, y1, x2, y2):
        return [x1 * u, y1 * u, x2 * u, y2 * u]

    if tipo == "camara":                            # filmadora: cuerpo + lente
        d.rounded_rectangle(r(2, 9, 21, 24), radius=3 * u, fill=color)
        d.polygon([(22 * u, 16.5 * u), (30 * u, 10 * u), (30 * u, 23 * u)], fill=color)
    else:                                           # PC: pantalla + pie
        d.rounded_rectangle(r(3, 5, 29, 21), radius=2 * u, outline=color, width=int(3 * u))
        d.rectangle(r(14, 21, 18, 26), fill=color)
        d.rounded_rectangle(r(9, 25.5, 23, 28.5), radius=1.5 * u, fill=color)
    # Raya: primero un borde del color de fondo (separa la raya del dibujo) y encima la raya
    d.line(r(4, 3, 28, 29), fill=fondo, width=int(7 * u))
    d.line(r(4, 3, 28, 29), fill=raya, width=int(3.2 * u))
    return im.resize((tam, tam), Image.LANCZOS)


REFRESCO_VIDEO_MS = 30                      # cada cuánto se revisa si hay un cuadro nuevo
AVISO_VISIBLE_MS = 10000                    # la píldora y la tarjeta se ven 10 s...
DESVANECER_MS = 1200                        # ...y luego se desvanecen en este tiempo
PASOS_DESVANECER = 15                       # cuadros del desvanecimiento (~80 ms cada uno)
TARJETA_VISIBLE_MS = AVISO_VISIBLE_MS       # cuánto dura la tarjeta de "nuevo avistamiento"
ALTO_LOGO_FS = 40                           # alto de la espiral de Colbún sobre el video (px)
MARGEN_LOGO_FS = 16                         # distancia de la espiral a los bordes del video (px)


class VistaEnVivo:
    """Ventana con el video de la cámara (o del video de respaldo)."""

    # =================================================================
    # Abrir y cerrar la ventana
    # =================================================================
    def camara_abierta(self):
        try:
            return self._ventana_cam is not None and bool(self._ventana_cam.winfo_exists())
        except tk.TclError:
            return False

    def abrir_camara(self, automatica=False):
        """Abre la ventana de la cámara (o la trae al frente si ya está abierta).
        En modo kiosco con dos pantallas va en la segunda, y como esa no es táctil el mismo
        botón la cierra. `automatica`: la abre la app, no el visitante (sin avisos)."""
        otra = self.pantalla_camara                 # None: una sola pantalla o sin modo kiosco
        if self.camara_abierta() and otra:
            if self.ajustes_pantallas["camara_siempre"]:
                self.toast_msg("📹  " + self.t("live_other_screen"))
            else:
                self.cerrar_camara()
            return
        if self.camara_abierta():
            v = self._ventana_cam
            v.deiconify()                           # por si estaba minimizada
            v.lift()
            v.focus_force()
            return

        v = self._ventana_cam = tk.Toplevel(self.app)
        v.minsize(640, 400)
        # Aparece un poco desplazada respecto de la ventana principal
        x = self.app.winfo_rootx() + 60
        y = self.app.winfo_rooty() + 40
        v.geometry(f"{ANCHO_CAMARA}x{ALTO_CAMARA}+{x}+{y}")
        v.protocol("WM_DELETE_WINDOW", self.cerrar_camara)
        # F11 pantalla completa; Esc sale de pantalla completa
        v.bind("<F11>", lambda e: self.alternar_pantalla_completa())
        v.bind("<Escape>", lambda e: self.alternar_pantalla_completa(False))
        if MODO_KIOSCO:
            # Sin barra de título: ocupa toda la pantalla y se cierra con su botón "Volver"
            self.kiosco_ventana(v, otra or self._pantalla_app)
            if otra:
                self.app.focus_force()              # se sigue usando la app en la pantalla táctil
                if not automatica:
                    siempre = self.ajustes_pantallas["camara_siempre"]
                    self.toast_msg("📹  " + self.t("live_other_screen" if siempre else "live_other_close"), 5000)
            else:
                v.focus_force()

        self._armar_camara()
        self.motor.visible = True                   # el motor analiza más rápido mientras se mira
        self.hablar(self.t("intro_live"))
        self._pintar_camara()

    def cerrar_camara(self):
        """Cierra la ventana y deja al motor trabajando despacio en segundo plano."""
        for nombre in ("_job_cam", "_job_tarjeta", "_job_pill", "_job_fade_pill", "_job_fade_tarjeta"):
            self._cancelar_job_cam(nombre)
        self.motor.visible = False
        if self.camara_abierta():
            self._ventana_cam.destroy()
            if MODO_KIOSCO:
                self.app.lift()
                self.app.focus_force()
        self._ventana_cam = None
        self.tarjeta_cam = None

    def refrescar_camara(self):
        """Rearma la ventana con el idioma, tema y tamaño de texto actuales
        (se llama cuando el visitante cambia la configuración)."""
        if self.camara_abierta():
            for nombre in ("_job_tarjeta", "_job_pill", "_job_fade_pill", "_job_fade_tarjeta"):
                self._cancelar_job_cam(nombre)
            self._armar_camara()

    def _cancelar_job_cam(self, nombre):
        job = getattr(self, nombre, None)
        if job:
            try:
                self.app.after_cancel(job)
            except Exception:
                pass
        setattr(self, nombre, None)

    # =================================================================
    # Contenido de la ventana
    # =================================================================
    def _armar_camara(self):
        p, v = self.p, self._ventana_cam
        for hijo in v.winfo_children():
            hijo.destroy()
        v.title(f"{self.t('nav_live')} · {self.t('app_title')}")
        v.configure(bg=p["VIDEO"])

        # Franja con los colores de la marca, igual que en la ventana principal
        franja = tk.Canvas(v, height=5, highlightthickness=0, bd=0, bg=p["SURFACE"])
        franja.pack(fill="x")
        franja.bind("<Configure>", lambda e: self._dibujar_franja(franja, e.width))

        # ---------- Recuadro del video ----------
        marco = tk.Frame(v, bg=p["VIDEO"])
        marco.pack(fill="both", expand=True)          # sin márgenes: el video llega a los bordes
        self.lbl_video = tk.Label(marco, bg=p["VIDEO"], fg="#C5CDD8", font=self.f(14),
                                  text=self.t("live_connecting"))
        self.lbl_video.pack(fill="both", expand=True)
        self._foto_video, self._n_video = None, -1   # se repinta desde cero
        self._rgb_video = None                       # último cuadro (para el color de los desvanecimientos)
        self._marco_video = marco

        # "Píldora" arriba a la izquierda: EN VIVO o video grabado (y por qué)
        self.pill_cam = tk.Label(marco, text="", bg=COLOR_EN_VIVO[0], fg=COLOR_EN_VIVO[1],
                                 font=self.f(10, True), padx=12, pady=6, compound="left")
        self.pill_cam.place(x=16, y=16)
        self._pill_estado = None                     # solo se redibuja cuando cambia
        self._iconos_pill = {}
        self._pill_pil = None                        # ícono actual de la píldora (Pillow), para desvanecerlo
        self._fade_pill = None                       # colores originales mientras se desvanece
        self._fade_tarjeta = None
        self._cam_foto_pil = None                    # foto de la tarjeta (Pillow), para desvanecerla

        # ---------- Tarjeta de "nuevo avistamiento" (abajo a la derecha, se oculta sola) ----------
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
        # Tocar la tarjeta la cierra antes de tiempo
        for w in (t, self.cam_foto, textos, *textos.winfo_children()):
            w.bind("<Button-1>", lambda e: self._ocultar_tarjeta())

        # ---------- Espiral de Colbún = botón "oculto" de pantalla completa ----------
        # Para el visitante es solo el ícono de la marca; al tocarlo, la ventana entra o
        # sale de pantalla completa (también con F11 / Esc).
        # La espiral se dibuja DENTRO de cada cuadro del video (no es un widget aparte):
        # así no queda ningún recuadro de fondo alrededor. El clic se detecta sobre el video.
        self._caja_logo_fs = None                    # (x0, y0, x1, y1) del ícono dentro del recuadro
        self.lbl_video.bind("<Button-1>", self._clic_video)

        # En modo kiosco la ventana no tiene barra de título: este botón la cierra
        # (con dos pantallas se cierra desde la app)
        if MODO_KIOSCO and not self.pantalla_camara:
            self.boton(marco, self.t("back"), self.cerrar_camara, "primario", tam=13
                       ).place(x=16, rely=1.0, y=-16, anchor="sw")

    def _dibujar_franja(self, c, ancho):
        p = self.p
        c.delete("all")
        tercio = ancho / 3
        for i, color in enumerate((p["C1"], p["C2"], p["C3"])):
            c.create_rectangle(i * tercio, 0, (i + 1) * tercio + 1, 5, fill=color, width=0)

    # =================================================================
    # Video
    # =================================================================
    def _pintar_camara(self):
        """Muestra el último cuadro del motor. Se repite cada REFRESCO_VIDEO_MS mientras
        la ventana esté abierta."""
        self._job_cam = None
        if not self.camara_abierta():
            return
        try:
            # Se le avisa al motor el tamaño del recuadro: así entrega el cuadro ya
            # escalado y en RGB (lo prepara en su propio hilo, no en el de la interfaz)
            ancho, alto = self.lbl_video.winfo_width(), self.lbl_video.winfo_height()
            if ancho > 50 and alto > 50:
                self.motor.tam_vista = (ancho, alto)
            rgb, estado, n = self.motor.obtener_vista()
            if cv2 is None:
                self.lbl_video.configure(text=self.t("no_cv"))
            elif rgb is not None and n != self._n_video:      # solo si llegó un cuadro nuevo
                self._n_video = n
                self._rgb_video = rgb
                img = self._poner_logo_fs(Image.fromarray(rgb))
                foto = self._foto_video
                if foto is not None and (foto.width(), foto.height()) == img.size:
                    foto.paste(img)                          # reutiliza la misma imagen de Tk
                else:
                    foto = self._foto_video = ImageTk.PhotoImage(img)
                    self.lbl_video.configure(image=foto, text="")
                    self.lbl_video.image = foto
            elif rgb is None and estado == "error":
                self.lbl_video.configure(image="", text=self.t("live_error"))
                self._foto_video = None              # al volver el video se vuelve a poner la imagen
            self._actualizar_pill(estado)
            self._job_cam = self.app.after(REFRESCO_VIDEO_MS, self._pintar_camara)
        except tk.TclError:
            pass                                    # la ventana se cerró mientras tanto

    def _actualizar_pill(self, estado):
        """Píldora según el origen del video:
            connected  verde   EN VIVO
            fallback   ámbar   cámara tachada: el servidor muestra su video grabado
            local      rojo    PC tachado: sin servidor, video grabado de este PC
            error      rojo    PC tachado: sin servidor y sin video local"""
        if estado == self._pill_estado:
            return
        self._pill_estado = estado
        # Cambió el estado de la conexión: se vuelve a mostrar (y se reinicia el desvanecimiento)
        self._cancelar_job_cam("_job_pill")
        self._cancelar_job_cam("_job_fade_pill")
        self._fade_pill = None
        self._pill_pil = None
        if estado == "connected":
            self.pill_cam.configure(text=self.t("live_on"), image="",
                                    bg=COLOR_EN_VIVO[0], fg=COLOR_EN_VIVO[1])
        elif estado == "fallback":
            self.pill_cam.configure(text="  " + self.t("live_rec_cam"),
                                    image=self._icono_pill("camara", COLOR_GRABADO, COLOR_TACHADO),
                                    bg=COLOR_GRABADO[0], fg=COLOR_GRABADO[1])
        elif estado in ("local", "error"):
            texto = self.t("live_rec_local" if estado == "local" else "live_no_server")
            self.pill_cam.configure(text="  " + texto,
                                    image=self._icono_pill("pc", COLOR_SIN_SERVIDOR, COLOR_SIN_SERVIDOR[1]),
                                    bg=COLOR_SIN_SERVIDOR[0], fg=COLOR_SIN_SERVIDOR[1])
        else:
            self.pill_cam.place_forget()
            return
        self.pill_cam.place(x=16, y=16)
        self._job_pill = self.app.after(AVISO_VISIBLE_MS, self._desvanecer_pill)

    def _desvanecer_pill(self):
        self._job_pill = None
        self._desvanecer("pill", self.pill_cam, [self.pill_cam], self.pill_cam.place_forget)

    def _icono_pill(self, tipo, colores, raya):
        """Ícono de la píldora, del tamaño del texto (se guarda para no redibujarlo)."""
        tam = max(16, int(21 * self.escala))
        clave = (tipo, tam, colores, raya)
        if clave not in self._iconos_pill:
            fondo, figura = colores
            pil = icono_tachado(tipo, tam, figura, fondo, raya)
            self._iconos_pill[clave] = (ImageTk.PhotoImage(pil), pil)
        foto, self._pill_pil = self._iconos_pill[clave]
        return foto

    # =================================================================
    # Nuevo avistamiento
    # =================================================================
    def _nuevo_avistamiento(self, ev):
        """Tarjeta no invasiva abajo a la derecha cuando el motor confirma un ave.
        `ev` viene de motor.eventos (los deja Componentes/Receptor.py). Si la ventana está
        cerrada no se muestra nada: el avistamiento igual quedó guardado y aparece
        en "Aves de hoy"."""
        if not self.camara_abierta() or self.tarjeta_cam is None:
            return
        ave = self.ave_por_id(ev.get("id_ave"))
        nombre = ave["nombre"] if ave else ev["clase"]
        # Foto: el recorte del ave que tomó la cámara (o, si no hay, la de referencia)
        # Si la tarjeta anterior se estaba desvaneciendo, recupera sus colores
        self._cancelar_job_cam("_job_fade_tarjeta")
        self._restaurar_colores(self._fade_tarjeta)
        self._fade_tarjeta = None
        foto, self._cam_foto_pil = None, None
        if cv2 is not None and ev.get("imagen") is not None:
            rgb = cv2.cvtColor(ev["imagen"], cv2.COLOR_BGR2RGB)
            self._cam_foto_pil = ImageOps.fit(Image.fromarray(rgb), (150, 112), Image.LANCZOS)
            foto = ImageTk.PhotoImage(self._cam_foto_pil)
        elif ave:
            foto = self.foto(ave["imagen"], 150, 112)
            real = self.resolver_imagen(ave["imagen"])
            if real:
                self._cam_foto_pil = ImageOps.fit(self._original(real), (150, 112), Image.LANCZOS)
        if foto:
            self.cam_foto.configure(image=foto)
            self.cam_foto.image = foto
        self.cam_nombre.configure(text=nombre)
        self.cam_hora.configure(text=f"🕒 {self.hora(ev['momento'])}")
        # Se muestra y se programa que se oculte sola
        self.tarjeta_cam.place(relx=1.0, rely=1.0, x=-18, y=-18, anchor="se")
        self.tarjeta_cam.lift()
        if self._job_tarjeta:
            self.app.after_cancel(self._job_tarjeta)
        self._job_tarjeta = self.app.after(TARJETA_VISIBLE_MS, self._desvanecer_tarjeta)
        self.hablar(f"{self.t('voz_nuevo')} {nombre}")

    def _desvanecer_tarjeta(self):
        """A los 10 s la tarjeta se esfuma (en vez de desaparecer de golpe)."""
        self._job_tarjeta = None
        t = self.tarjeta_cam
        if t is None:
            return
        widgets = [t] + [w for w in self._descendientes(t)]
        self._desvanecer("tarjeta", t, widgets, self._ocultar_tarjeta)

    def _ocultar_tarjeta(self):
        """Oculta la tarjeta al instante (al tocarla o al terminar de desvanecerse)."""
        self._cancelar_job_cam("_job_tarjeta")
        self._cancelar_job_cam("_job_fade_tarjeta")
        try:
            if self.tarjeta_cam is not None:
                self.tarjeta_cam.place_forget()
            self._restaurar_colores(self._fade_tarjeta)    # queda lista para el próximo aviso
        except tk.TclError:
            pass
        self._fade_tarjeta = None

    # =================================================================
    # Desvanecimiento de los avisos
    # =================================================================
    # Tkinter no tiene transparencia por widget. Para que un aviso "se esfume" se mezclan,
    # paso a paso, sus colores con el color del video que tiene detrás (el promedio de esa
    # zona del cuadro actual): al final queda del mismo color que el video y se oculta.
    @staticmethod
    def _descendientes(widget):
        for hijo in widget.winfo_children():
            yield hijo
            yield from VistaEnVivo._descendientes(hijo)

    def _color_detras(self, widget):
        """Color promedio del video justo detrás de `widget` (o el fondo del recuadro)."""
        fondo = self.p["VIDEO"]
        rgb = self._rgb_video
        if rgb is None:
            return fondo
        try:
            ih, iw = rgb.shape[:2]
            dx = (self.lbl_video.winfo_width() - iw) // 2       # el cuadro va centrado en el recuadro
            dy = (self.lbl_video.winfo_height() - ih) // 2
            x, y = widget.winfo_x() - dx, widget.winfo_y() - dy
            x0, y0 = max(0, x), max(0, y)
            x1, y1 = min(iw, x + widget.winfo_width()), min(ih, y + widget.winfo_height())
            if x1 <= x0 or y1 <= y0:
                return fondo
            zona = rgb[y0:y1:4, x0:x1:4].reshape(-1, 3).mean(axis=0)
            return "#%02X%02X%02X" % tuple(int(c) for c in zona)
        except Exception:
            return fondo

    def _desvanecer(self, tipo, base, widgets, al_terminar):
        """Mezcla los colores de `widgets` hacia el color del video detrás de `base` y al
        terminar llama a `al_terminar`. `tipo`: "pill" o "tarjeta"."""
        job = "_job_fade_" + tipo
        self._cancelar_job_cam(job)
        try:
            destino = self._color_detras(base)
            originales = []                          # (widget, opción, color original)
            for w in widgets:
                for opcion in ("bg", "fg", "highlightbackground"):
                    try:
                        valor = str(w.cget(opcion))
                    except tk.TclError:
                        continue
                    if valor.startswith("#") and len(valor) == 7:
                        originales.append((w, opcion, valor))
        except tk.TclError:
            return
        setattr(self, "_fade_" + tipo, originales)
        # Imágenes que también se esfuman (ícono de la píldora o foto de la tarjeta)
        if tipo == "pill":
            imagen, etiqueta = self._pill_pil, self.pill_cam
        else:
            imagen, etiqueta = self._cam_foto_pil, self.cam_foto
        pasos, espera = PASOS_DESVANECER, max(10, DESVANECER_MS // PASOS_DESVANECER)

        def paso(i):
            setattr(self, job, None)
            try:
                if not self.camara_abierta():
                    return
                t = i / pasos
                for w, opcion, valor in originales:
                    w.configure(**{opcion: Estilo.mezclar(valor, destino, t)})
                if imagen is not None:
                    solido = Image.new(imagen.mode, imagen.size, Estilo.hex_a_rgb(destino) +
                                       ((255,) if imagen.mode == "RGBA" else ()))
                    mezcla = Image.blend(imagen, solido, t)
                    if imagen.mode == "RGBA":
                        mezcla.putalpha(imagen.getchannel("A"))
                    foto = ImageTk.PhotoImage(mezcla)
                    etiqueta.configure(image=foto)
                    etiqueta.image = foto
                if i < pasos:
                    setattr(self, job, self.app.after(espera, lambda: paso(i + 1)))
                else:
                    al_terminar()
            except tk.TclError:
                pass

        paso(1)

    def _restaurar_colores(self, originales):
        """Devuelve a un aviso sus colores (se llama antes de volver a mostrarlo)."""
        for w, opcion, valor in originales or ():
            try:
                w.configure(**{opcion: valor})
            except tk.TclError:
                pass

    # =================================================================
    # Botón oculto de pantalla completa
    # =================================================================
    def _cargar_logo_fs(self):
        """Espiral de Colbún (Style/Brand/LogoColbunICON.png) a color; en alto contraste,
        toda blanca. Se carga una vez por versión."""
        version = "una_tinta" if self.contraste else "color"
        if not hasattr(self, "_logos_fs"):
            self._logos_fs = {}
        if version not in self._logos_fs:
            logo = None
            if os.path.isfile(RUTA_ICONO_LOGO):
                try:
                    alto = max(30, int(ALTO_LOGO_FS * self.escala))
                    if version == "una_tinta":
                        logo = Efectos.logo_una_tinta(RUTA_ICONO_LOGO, alto)
                    else:
                        logo = Image.open(RUTA_ICONO_LOGO).convert("RGBA")
                        logo = logo.resize((round(logo.width * alto / logo.height), alto), Image.LANCZOS)
                except Exception as error:
                    print(f"[AVISO] No se pudo cargar el ícono de Colbún: {error}")
            else:
                print(f"[AVISO] Falta el ícono de Colbún: {RUTA_ICONO_LOGO}")
            self._logos_fs[version] = logo
        return self._logos_fs[version]

    def _logo_fs_listo(self):
        """Espiral con una sombra suave ya incluida (RGBA), lista para pegar sobre el video."""
        version = "una_tinta" if self.contraste else "color"
        if not hasattr(self, "_logos_fs_listos"):
            self._logos_fs_listos = {}
        if version not in self._logos_fs_listos:
            logo = self._cargar_logo_fs()
            listo = None
            if logo is not None:
                # La sombra ayuda a que se lea sobre cielo claro; al ser RGBA se mezcla
                # con los píxeles reales del video (sin recuadro de fondo)
                listo = Image.new("RGBA", (logo.width + 3, logo.height + 3), (0, 0, 0, 0))
                sombra = Image.new("RGBA", logo.size, (0, 0, 0, 0))
                sombra.putalpha(logo.getchannel("A").point(lambda a: a * 90 // 255))
                listo.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(2)), (1, 1))
                listo.alpha_composite(logo)
            self._logos_fs_listos[version] = listo
        return self._logos_fs_listos[version]

    def _poner_logo_fs(self, img):
        """Pega la espiral en la esquina superior derecha del cuadro y recuerda dónde quedó
        (en coordenadas del recuadro del video) para detectar el clic."""
        logo = self._logo_fs_listo()
        if logo is None or img.width < logo.width + 2 * MARGEN_LOGO_FS:
            self._caja_logo_fs = None
            return img
        x, y = img.width - logo.width - MARGEN_LOGO_FS, MARGEN_LOGO_FS
        img.paste(logo, (x, y), logo)
        try:
            dx = (self.lbl_video.winfo_width() - img.width) // 2     # el cuadro va centrado
            dy = (self.lbl_video.winfo_height() - img.height) // 2
            self._caja_logo_fs = (dx + x, dy + y, dx + x + logo.width, dy + y + logo.height)
        except tk.TclError:
            pass
        return img

    def _clic_video(self, e):
        """Tocar la espiral (con un margen extra, para el dedo) alterna la pantalla completa."""
        caja = self._caja_logo_fs
        if caja and caja[0] - 10 <= e.x <= caja[2] + 10 and caja[1] - 10 <= e.y <= caja[3] + 10:
            self.alternar_pantalla_completa()

    def _en_pantalla_completa(self):
        try:
            return self.camara_abierta() and bool(self._ventana_cam.attributes("-fullscreen"))
        except tk.TclError:
            return False

    def alternar_pantalla_completa(self, valor=None):
        """Pone la ventana de la cámara en pantalla completa (o la saca). Sin `valor`, alterna.
        Se llama al tocar el logo de Colbún, con F11 y con Esc."""
        if MODO_KIOSCO or not self.camara_abierta():
            return                                  # en modo kiosco siempre es pantalla completa
        if valor is None:
            valor = not self._en_pantalla_completa()
        self._ventana_cam.attributes("-fullscreen", valor)
