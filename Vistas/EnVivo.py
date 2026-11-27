# =====================================================================
# Vistas/EnVivo.py — cámara en vivo, en una ventana aparte.
#
# El botón "Cámara en vivo" del menú abre una SEGUNDA ventana con el video; la
# ventana principal sigue igual (se puede seguir navegando). Si ya está abierta,
# el botón solo la trae al frente. Al cerrarla, el motor vuelve a analizar despacio.
#
# Contiene: abrir/cerrar la ventana, pintar el video (limpio, sin recuadros) y la
# tarjeta no invasiva de "nuevo avistamiento".
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la aplicación, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import time
import tkinter as tk

from PIL import Image, ImageDraw, ImageOps, ImageTk

import Estilo
from Config import ALTO_CAMARA, ANCHO_CAMARA
from Componentes import Efectos
from Negocio import Historial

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
def icono_pantalla_completa(tam, salir=False):
    """Botón cuadrado semitransparente con 4 esquinas blancas: hacia afuera (entrar a
    pantalla completa) o hacia adentro (`salir=True`). Dibujado a 4x para bordes suaves."""
    k = 4
    lado = tam * k
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, lado - 1, lado - 1), radius=lado // 4, fill=(6, 22, 34, 170))
    u = lado / 32
    g = int(2.6 * u)                                # grosor de las líneas
    a, b, largo = 9 * u, 23 * u, 5 * u              # dónde van las esquinas y su largo
    for cx, sx in ((a, 1), (b, -1)):
        for cy, sy in ((a, 1), (b, -1)):
            if salir:                               # esquinas hacia adentro
                sx2, sy2 = -sx, -sy
            else:
                sx2, sy2 = sx, sy
            d.line([(cx, cy), (cx + sx2 * largo, cy)], fill="#FFFFFF", width=g)
            d.line([(cx, cy), (cx, cy + sy2 * largo)], fill="#FFFFFF", width=g)
    return im.resize((tam, tam), Image.LANCZOS)


REFRESCO_VIDEO_MS = 30                      # cada cuánto se revisa si hay un cuadro nuevo
TARJETA_VISIBLE_MS = 8000                   # cuánto dura la tarjeta de "nuevo avistamiento"
FONDO_CINE = "#0A1622"                      # fondo oscuro de la ventana (diseño Figma)
RADIO_VIDEO = 22                            # esquinas redondeadas del video
PILDORA_VISIBLE_S = 10                      # el aviso de conexión se ve 10 s...
PILDORA_DESVANECE_S = 1.2                   # ...y luego se desvanece en este tiempo
TAM_BOTON_FS = 44                           # botón oculto de pantalla completa (arriba a la derecha)
ZONA_FS = 80                                # zona sensible: el botón aparece al pasar el mouse por aquí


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

    def abrir_camara(self):
        """Abre la ventana de la cámara (o la trae al frente si ya está abierta)."""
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

        self._armar_camara()
        self.motor.visible = True                   # el motor analiza más rápido mientras se mira
        self.hablar(self.t("intro_live"))
        self._pintar_camara()

    def cerrar_camara(self):
        """Cierra la ventana y deja al motor trabajando despacio en segundo plano."""
        for nombre in ("_job_cam", "_job_tarjeta"):
            job = getattr(self, nombre)
            if job:
                try:
                    self.app.after_cancel(job)
                except Exception:
                    pass
                setattr(self, nombre, None)
        self.motor.visible = False
        if self.camara_abierta():
            self._ventana_cam.destroy()
        self._ventana_cam = None
        self.tarjeta_cam = None

    def refrescar_camara(self):
        """Rearma la ventana con el idioma, tema y tamaño de texto actuales
        (se llama cuando el visitante cambia la configuración)."""
        if self.camara_abierta():
            self._armar_camara()

    # =================================================================
    # Contenido de la ventana
    # =================================================================
    def _armar_camara(self):
        p, v = self.p, self._ventana_cam
        for hijo in v.winfo_children():
            hijo.destroy()
        v.title(f"{self.t('nav_live')} · {self.t('app_title')}")
        cine = "#000000" if self.contraste else FONDO_CINE      # fondo oscuro tipo cine (diseño Figma)
        v.configure(bg=cine)

        # Franja con los colores de la marca, igual que en la ventana principal
        franja = tk.Canvas(v, height=5, highlightthickness=0, bd=0, bg=p["SURFACE"])
        franja.pack(fill="x")
        franja.bind("<Configure>", lambda e: self._dibujar_franja(franja, e.width))

        # ---------- Fila inferior: datos del día (chips oscuros) ----------
        self._fila_chips = tk.Frame(v, bg=cine)
        self._fila_chips.pack(side="bottom", fill="x", padx=24, pady=(0, 16))
        self._chips_camara()

        # ---------- Recuadro del video ----------
        # Las esquinas redondeadas, la píldora EN VIVO y la tarjeta de "nuevo avistamiento"
        # se dibujan sobre cada cuadro del video (ver _decorar_cuadro): así tienen fondo
        # transparente, cosa que un widget de Tkinter encima del video no puede tener.
        self.lbl_video = tk.Label(v, bg=cine, fg="#C5CDD8", font=self.f(14), text=self.t("live_connecting"))
        self.lbl_video.pack(fill="both", expand=True, padx=24, pady=(18, 14))
        self.lbl_video.bind("<Button-1>", self._clic_video)
        # Botón oculto de pantalla completa: solo aparece con el mouse en la esquina superior derecha
        self.lbl_video.bind("<Motion>", self._mover_sobre_video)
        self.lbl_video.bind("<Leave>", lambda e: self._mostrar_boton_fs(False))
        self._boton_fs_visible = False
        self._cuadro_tam = None                      # tamaño del último cuadro dibujado
        self._foto_video, self._n_video = None, -1   # se repinta desde cero
        self._cine = cine
        self._pill_img = None                        # píldora EN VIVO ya dibujada (RGBA)
        self._pill_estado = None
        self._tarjeta_img = None                     # tarjeta de nuevo avistamiento (RGBA) o None
        self._tarjeta_caja = None                    # dónde quedó dibujada (para cerrarla con un clic)
        self.tarjeta_cam = True                      # la ventana está lista para mostrar avisos

    def _poner_pildora(self, texto, colores, icono=None):
        """Prepara la píldora EN VIVO / video grabado (solo si cambió el estado).
        `icono`: None o (tipo, raya) para dibujar la cámara o el PC tachado a la izquierda."""
        if (texto, colores, icono) == self._pill_estado:
            return
        self._pill_estado = (texto, colores, icono)
        self._pill_desde = time.monotonic()          # se muestra 10 s y luego se desvanece
        if not texto:
            self._pill_img = None
            return
        # Se dibuja con Pillow: "▶" no existe en esa fuente, se usa "●"
        texto = texto.replace("▶", "●")
        if icono is None:
            self._pill_img = Efectos.pildora_con_texto(texto, colores[0], colores[1], 16)
            return
        tipo, raya = icono
        fuente = Efectos._fuente_pil(16)
        lado = 24
        ancho = int(fuente.getlength(texto)) + lado + 52
        alto = 16 + 24
        img = Efectos.pildora(ancho, alto, colores[0]).copy()
        dibujo = icono_tachado(tipo, lado, colores[1], colores[0], raya)
        img.alpha_composite(dibujo, (20, (alto - lado) // 2))
        ImageDraw.Draw(img).text((20 + lado + 8, alto / 2), texto, font=fuente,
                                 fill=Efectos._hex(colores[1]), anchor="lm")
        self._pill_img = img

    def _actualizar_pill(self, estado):
        """Píldora según el origen del video:
            connected  verde   EN VIVO
            fallback   ámbar   cámara tachada: el servidor muestra su video grabado
            local      rojo    PC tachado: sin servidor, video grabado de este PC
            error      rojo    PC tachado: sin servidor y sin video local"""
        if estado == "connected":
            self._poner_pildora(self.t("live_on"), COLOR_EN_VIVO)
        elif estado == "fallback":
            self._poner_pildora(self.t("live_rec_cam"), COLOR_GRABADO, ("camara", COLOR_TACHADO))
        elif estado in ("local", "error"):
            texto = self.t("live_rec_local" if estado == "local" else "live_no_server")
            self._poner_pildora(texto, COLOR_SIN_SERVIDOR, ("pc", COLOR_SIN_SERVIDOR[1]))
        else:
            self._poner_pildora(None, None)

    def _decorar_cuadro(self, img):
        """Esquinas redondeadas + píldora + tarjeta, dibujadas sobre el cuadro del video."""
        w, h = img.size
        clave = (w, h, self._cine)
        if getattr(self, "_mascara_video", (None,))[0] != clave:
            mascara = ImageOps.invert(Efectos.mascara_redondeada(w, h, RADIO_VIDEO))
            self._mascara_video = (clave, mascara, Image.new("RGB", (w, h), Efectos._hex(self._cine)))
        _, mascara, fondo = self._mascara_video
        img.paste(fondo, (0, 0), mascara)            # fuera de las esquinas: color de la ventana
        pill = self._pill_visible()
        if pill is not None:
            img.paste(pill, (20, 20), pill)
        self._cuadro_tam = (w, h)
        if self._boton_fs_visible:
            boton = self._icono_fs()
            img.paste(boton, (w - TAM_BOTON_FS - 16, 16), boton)
        self._tarjeta_caja = None
        if self._tarjeta_img is not None:
            tw, th = self._tarjeta_img.size
            x, y = w - tw - 22, h - th - 22
            img.paste(self._tarjeta_img, (x, y), self._tarjeta_img)
            self._tarjeta_caja = (x, y, x + tw, y + th, w, h)
        return img

    def _pill_visible(self):
        """La píldora de conexión se ve PILDORA_VISIBLE_S segundos y después se desvanece
        en PILDORA_DESVANECE_S. Vuelve a aparecer si cambia el estado de la conexión."""
        if self._pill_img is None:
            return None
        t = time.monotonic() - self._pill_desde - PILDORA_VISIBLE_S
        if t <= 0:
            return self._pill_img
        if t >= PILDORA_DESVANECE_S:
            return None
        opacidad = 1 - t / PILDORA_DESVANECE_S
        pill = self._pill_img.copy()
        pill.putalpha(pill.getchannel("A").point(lambda a: int(a * opacidad)))
        return pill

    # ---------- Botón oculto de pantalla completa ----------
    def _en_zona_fs(self, e):
        """True si el mouse (o el toque) está en la esquina superior derecha del video."""
        w, h = self._cuadro_tam or (self.lbl_video.winfo_width(), self.lbl_video.winfo_height())
        dx = (self.lbl_video.winfo_width() - w) / 2
        dy = (self.lbl_video.winfo_height() - h) / 2
        x, y = e.x - dx, e.y - dy
        return w - ZONA_FS <= x <= w and 0 <= y <= ZONA_FS

    def _mover_sobre_video(self, e):
        self._mostrar_boton_fs(self._en_zona_fs(e))

    def _mostrar_boton_fs(self, si):
        if si != self._boton_fs_visible:
            self._boton_fs_visible = si
            self._n_video = -1                       # se repinta con el próximo cuadro
            try:
                self.lbl_video.configure(cursor="hand2" if si else "")
            except tk.TclError:
                pass

    def _icono_fs(self):
        """Ícono del botón según el estado (entrar o salir de pantalla completa), en caché."""
        salir = self._en_pantalla_completa()
        if not hasattr(self, "_iconos_fs"):
            self._iconos_fs = {}
        if salir not in self._iconos_fs:
            self._iconos_fs[salir] = icono_pantalla_completa(TAM_BOTON_FS, salir)
        return self._iconos_fs[salir]

    def _en_pantalla_completa(self):
        try:
            return self.camara_abierta() and bool(self._ventana_cam.attributes("-fullscreen"))
        except tk.TclError:
            return False

    def alternar_pantalla_completa(self, valor=None):
        """Pone la ventana de la cámara en pantalla completa (o la saca). Sin `valor`, alterna."""
        if not self.camara_abierta():
            return
        if valor is None:
            valor = not self._en_pantalla_completa()
        self._ventana_cam.attributes("-fullscreen", valor)
        self._n_video = -1                           # el ícono cambia en el próximo cuadro

    def _clic_video(self, e):
        """Clic en la esquina superior derecha: pantalla completa. Tocar la tarjeta de
        nuevo avistamiento la cierra antes de tiempo."""
        if self._en_zona_fs(e):
            self.alternar_pantalla_completa()
            return
        caja = self._tarjeta_caja
        if not caja:
            return
        x0, y0, x1, y1, w, h = caja
        # El cuadro está centrado en el recuadro: se pasa el clic a coordenadas del cuadro
        dx = (self.lbl_video.winfo_width() - w) / 2
        dy = (self.lbl_video.winfo_height() - h) / 2
        if x0 <= e.x - dx <= x1 and y0 <= e.y - dy <= y1:
            self._ocultar_tarjeta()

    def _chips_camara(self):
        """Fila de chips oscuros bajo el video: avistamientos de hoy, especies, la más vista
        y el atajo de pantalla completa. Se actualiza con cada avistamiento nuevo."""
        fila = getattr(self, "_fila_chips", None)
        if fila is None or not fila.winfo_exists():
            return
        cine = fila["bg"]
        for hijo in fila.winfo_children():
            hijo.destroy()
        filas = Historial.obtener_avistamientos_hoy()
        resumen = Historial.resumir_por_ave(filas)
        datos = [("🔭", f"{len(filas)} {self.t('sightings')}", self.p["C3"]),
                 ("🍃", f"{len(resumen)} {self.t('different_species')}", self.p["C2"])]
        if resumen:
            mas = self.ave_por_id(max(resumen, key=lambda r: r["veces"])["id_ave"])
            if mas:
                datos.append(("★", f"{self.t('most_seen')}: {mas['nombre']}", Estilo.AMARILLO))
        for icono, texto, color in datos:
            self.chip(fila, icono, texto, color, fondo=cine, oscuro=True, tam=10).pack(side="left", padx=(0, 10))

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
                img = self._decorar_cuadro(Image.fromarray(rgb))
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
        foto = None
        if cv2 is not None and ev.get("imagen") is not None:
            foto = Image.fromarray(cv2.cvtColor(ev["imagen"], cv2.COLOR_BGR2RGB))
        elif ave and self.resolver_imagen(ave["imagen"]):
            foto = self._original(self.resolver_imagen(ave["imagen"]))
        p = self.p
        self._tarjeta_img = Efectos.tarjeta_avistamiento(
            foto, "●  " + self.t("new_sighting"), nombre, f"{self.t('last_seen')} {self.hora(ev['momento'])}",
            p["SURFACE"], p["C3"], p["TITULO"], p["MUTED"])
        if self._job_tarjeta:
            self.app.after_cancel(self._job_tarjeta)
        self._job_tarjeta = self.app.after(TARJETA_VISIBLE_MS, self._ocultar_tarjeta)
        self.hablar(f"{self.t('voz_nuevo')} {nombre}")
        self.app.after(1500, self._chips_camara)      # da tiempo a que la base registre el avistamiento

    def _ocultar_tarjeta(self):
        self._job_tarjeta = None
        try:
            self._tarjeta_img = None                 # desaparece en el próximo cuadro
        except tk.TclError:
            pass
