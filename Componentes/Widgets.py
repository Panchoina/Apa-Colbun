# =====================================================================
# Componentes/Widgets.py — piezas de interfaz reutilizables.
#
#   BarraDesplazamiento  barra de scroll liviana (reemplaza a ttk.Scrollbar, que era lenta)
#   Desplazable          contenedor con scroll vertical suave
#   GrillaResponsive     grilla de tarjetas que cambia de columnas según el ancho
#   Carrusel             fotos con flechas, puntos, avance automático y desvanecimiento
# =====================================================================
import tkinter as tk

from PIL import Image, ImageTk

from Componentes import Efectos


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
        self._activa = False                        # True con el mouse encima (más gruesa y azul)
        self._foto = None
        self._forma = None                          # (grosor, largo, color) de la imagen actual
        self.pulgar = self.create_image(0, 0, anchor="n")
        self.bind("<Configure>", lambda e: self._dibujar())
        self.bind("<Enter>", lambda e: self._resaltar(True))
        self.bind("<Leave>", lambda e: self._agarre is None and self._resaltar(False))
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

    def _resaltar(self, si):
        self._activa = si
        self._dibujar()

    def _dibujar(self):
        alto = self.winfo_height()
        if self.fin - self.ini >= 0.999 or alto < 20:
            self.itemconfigure(self.pulgar, state="hidden")
            return
        x, borde = self.ancho / 2, 6
        y1 = borde + self.ini * (alto - 2 * borde)
        y2 = min(alto - borde, max(y1 + 24, borde + self.fin * (alto - 2 * borde)))
        # La píldora es una imagen suavizada; solo se vuelve a generar si cambia su
        # tamaño o color (al desplazarse solo se mueve, así que no cuesta nada)
        grosor = 8 if self._activa else 6
        forma = (grosor, int(y2 - y1), self.color_activo if self._activa else self.color)
        if forma != self._forma:
            self._forma = forma
            self._foto = ImageTk.PhotoImage(Efectos.barra_vertical(*forma))
            self.itemconfigure(self.pulgar, image=self._foto)
        self.coords(self.pulgar, x, y1)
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
            self._resaltar(False)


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
        """Recalcula columnas y tamaño de tarjeta para `ancho`; solo rearma si cambiaron."""
        util = max(300, ancho - self.margen)
        # Tantas columnas como quepan con el ancho mínimo (máximo max_cols)
        cols = max(1, min(self.max_cols, (util + self.gap) // (self.minimo + self.gap)))
        # Ancho redondeado a múltiplos de 10 px: así pequeños cambios no rearman la grilla
        w = ((util - self.gap * (cols - 1)) // cols // 10) * 10
        h = int(w * self.ratio)
        firma = (cols, w)
        if firma == self._firma:                    # mismo diseño que antes: no hay nada que hacer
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
            # Sin separación extra: cada tarjeta ya trae su propio margen de gap/2 para la sombra
            tarjeta.grid(row=i // cols, column=i % cols, padx=0, pady=0, sticky="n")


class Carrusel:
    """Carrusel de fotos con flechas, puntos y avance automático. Al pasar de una foto a
    otra, la nueva aparece con un desvanecimiento (fundido cruzado)."""

    DURACION_FUNDIDO_MS = 450    # cuánto dura el desvanecimiento
    PASOS_FUNDIDO = 15           # cuadros del desvanecimiento (~30 ms cada uno)

    def __init__(self, app, parent, items, ancho, alto):
        self.app, self.items, self.i = app, items, 0
        self.ancho, self.alto, self.job = ancho, alto, None
        self._tk = None              # una sola imagen de Tk: en cada paso se "pinta" encima
        self._mostrada = None        # imagen de PIL que se ve ahora (sirve de punto de partida)
        self._job_fundido = None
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

    def mostrar(self, fundido=False):
        p = self.app.p
        item = self.items[self.i]
        nueva = self.app.imagen_ajustada(item["ruta"], self.ancho, self.alto)
        self._cancelar_fundido()
        if nueva is None:                            # sin foto: ícono en su lugar
            self.lbl.configure(image="", text="🖼")
            self._tk = self._mostrada = None
        elif fundido and self._mostrada is not None and self._tk is not None:
            self._fundir(self._mostrada, nueva, 1)   # desde lo que se ve ahora hacia la nueva
        else:
            self._poner(nueva)
        self.leyenda.configure(text=item["leyenda"])
        if not self.puntos.winfo_children():          # los puntos se crean una sola vez
            for _ in self.items:
                tk.Label(self.puntos, text="●", bg=p["SURFACE"], font=self.app.f(10)).pack(
                    side="left", padx=2)
        for k, punto in enumerate(self.puntos.winfo_children()):
            punto.configure(fg=p["ACCENT"] if k == self.i else p["BORDER"])

    def _poner(self, imagen):
        """Muestra `imagen` (PIL) de una vez, reutilizando la misma imagen de Tk."""
        if self._tk is None or (self._tk.width(), self._tk.height()) != imagen.size:
            self._tk = ImageTk.PhotoImage(imagen)
            self.lbl.configure(image=self._tk, text="")
            self.lbl.image = self._tk
        else:
            self._tk.paste(imagen)
        self._mostrada = imagen

    def _fundir(self, desde, hasta, paso):
        """Un paso del desvanecimiento: mezcla las dos fotos y programa el siguiente."""
        self._job_fundido = None
        try:
            if not self.lbl.winfo_exists():
                return
            t = paso / self.PASOS_FUNDIDO
            t = t * t * (3 - 2 * t)                  # empieza y termina suave
            if paso >= self.PASOS_FUNDIDO:
                self._poner(hasta)
                return
            self._poner(Image.blend(desde, hasta, t))
            self._job_fundido = self.app.app.after(
                self.DURACION_FUNDIDO_MS // self.PASOS_FUNDIDO,
                lambda: self._fundir(desde, hasta, paso + 1))
        except (tk.TclError, ValueError):
            try:                                     # si algo falla, se muestra la foto nueva sin animar
                self._poner(hasta)
            except tk.TclError:
                pass                                 # la pantalla ya se cerró

    def _cancelar_fundido(self):
        if self._job_fundido:
            try:
                self.app.app.after_cancel(self._job_fundido)
            except Exception:
                pass
            self._job_fundido = None

    def mover(self, delta, manual=False):
        self.i = (self.i + delta) % len(self.items)
        self.mostrar(fundido=True)
        if manual:                       # si el visitante toma el control, espera más antes de avanzar
            self._cancelar_auto()        # (solo el avance automático: el fundido sigue)
            self.job = self.app.app.after(8000, self._auto)

    def _auto(self):
        try:
            if self.marco.winfo_exists():
                self.mover(1)
                self.job = self.app.app.after(5000, self._auto)
        except tk.TclError:
            pass

    def detener(self):
        """Al salir de la pantalla: frena el avance automático y el fundido."""
        self._cancelar_fundido()
        self._cancelar_auto()

    def _cancelar_auto(self):
        if self.job:
            try:
                self.app.app.after_cancel(self.job)
            except Exception:
                pass
            self.job = None
