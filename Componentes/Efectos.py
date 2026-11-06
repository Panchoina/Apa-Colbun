# =====================================================================
# Componentes/Efectos.py — efectos visuales y animaciones.
#
# Tkinter no tiene esquinas redondeadas, sombras ni transparencias, así que aquí
# se dibujan con Pillow (como imágenes) y se animan con after():
#
#   animar(...)            mueve un valor de A a B en N pasos con aceleración suave
#   fondo_tarjeta(...)     tarjeta redondeada con sombra (normal o "elevada")
#   redondear(...)         recorta las esquinas de una foto
#   oscurecer_para_texto   degradado oscuro sobre una foto para que el texto se lea
#   circulo, anillo, barra, sello, boton_reproducir   figuras con bordes suaves
#   Confeti                lluvia de papelitos sobre la ventana (ventana transparente)
#
# Las imágenes se generan una sola vez por tamaño y color (caché): así las
# animaciones solo mueven cosas ya dibujadas y la interfaz sigue fluida.
# =====================================================================
import math
import random
import tkinter as tk
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

# Supermuestreo: se dibuja al doble de tamaño y se reduce, así los bordes curvos
# quedan suaves (Tkinter no suaviza las curvas por su cuenta)
_SS = 2


# ---------- Animación genérica ----------
def suavizar(t):
    """Curva "ease-out": empieza rápido y frena al final (se ve natural)."""
    return 1 - (1 - t) ** 3


def animar(widget, pasos, ms, funcion, al_terminar=None, retraso=0):
    """Llama a funcion(t) con t de 0 a 1 (ya suavizado) durante `pasos` cuadros,
    uno cada `ms` milisegundos. Se detiene sola si el widget se destruye.

    Importante: los cuadros se programan en la ventana PRINCIPAL (raiz.after), no en el
    widget. Si se programaran en el widget y este se destruyera a mitad de la animación
    (por ejemplo, al cambiar de pantalla), Tkinter dejaría un llamado pendiente con un
    nombre que Python puede reutilizar para otra función, y llamaría a la equivocada."""
    raiz = widget._root()

    def paso(i):
        try:
            if not widget.winfo_exists():
                return
            funcion(suavizar(i / pasos))
            if i < pasos:
                raiz.after(ms, lambda: paso(i + 1))
            elif al_terminar:
                al_terminar()
        except tk.TclError:
            pass                                # la pantalla se cerró a mitad de la animación
    raiz.after(retraso, lambda: paso(0))


# ---------- Formas redondeadas ----------
def _hex(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


@lru_cache(maxsize=64)
def fondo_tarjeta(ancho, alto, radio, superficie, borde, fondo, margen, elevada=False):
    """Imagen de una tarjeta redondeada con sombra suave, sobre el color `fondo`.

    El tamaño total es (ancho + 2·margen) × (alto + 2·margen): el margen deja lugar a
    la sombra. Con `elevada=True` la tarjeta sube 3 px y la sombra crece (efecto al
    pasar el mouse)."""
    W, H = (ancho + 2 * margen) * _SS, (alto + 2 * margen) * _SS
    lienzo = Image.new("RGB", (W, H), _hex(fondo))
    subida = 3 * _SS if elevada else 0
    # Sombra: rectángulo oscuro desenfocado, un poco más abajo que la tarjeta
    sombra = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(sombra)
    desplazamiento = (6 if elevada else 3) * _SS
    x0, y0 = margen * _SS, margen * _SS - subida + desplazamiento
    d.rounded_rectangle((x0, y0, x0 + ancho * _SS, y0 + alto * _SS), radio * _SS,
                        fill=70 if elevada else 45)
    sombra = sombra.filter(ImageFilter.GaussianBlur((7 if elevada else 4) * _SS))
    lienzo.paste(Image.new("RGB", (W, H), (20, 40, 55)), (0, 0), sombra)
    # Cuerpo de la tarjeta (con borde)
    d = ImageDraw.Draw(lienzo)
    x0, y0 = margen * _SS, margen * _SS - subida
    d.rounded_rectangle((x0, y0, x0 + ancho * _SS - 1, y0 + alto * _SS - 1), radio * _SS,
                        fill=_hex(superficie), outline=_hex(borde), width=2 * _SS if elevada else _SS)
    return lienzo.resize((W // _SS, H // _SS), Image.LANCZOS)


@lru_cache(maxsize=64)
def pildora(ancho, alto, color):
    """Botón con forma de píldora y esquinas TRANSPARENTES (imagen RGBA): se puede poner
    sobre una foto sin que se vea un rectángulo alrededor."""
    im = Image.new("RGBA", (ancho * _SS, alto * _SS), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, ancho * _SS - 1, alto * _SS - 1), alto * _SS // 2,
                                         fill=_hex(color) + (255,))
    return im.resize((ancho, alto), Image.LANCZOS)


def mascara_redondeada(ancho, alto, radio, arriba=True, abajo=True):
    """Máscara (blanco = visible) con las esquinas redondeadas elegidas."""
    m = Image.new("L", (ancho * _SS, alto * _SS), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, ancho * _SS - 1, alto * _SS - 1), radio * _SS, fill=255)
    if not arriba:                              # esquinas de arriba rectas
        d.rectangle((0, 0, ancho * _SS, radio * _SS), fill=255)
    if not abajo:                               # esquinas de abajo rectas
        d.rectangle((0, (alto - radio) * _SS, ancho * _SS, alto * _SS), fill=255)
    return m.resize((ancho, alto), Image.LANCZOS)


def redondear(imagen, radio, fondo, arriba=True, abajo=True):
    """Foto con esquinas redondeadas; lo recortado se pinta con el color `fondo`."""
    base = Image.new("RGB", imagen.size, _hex(fondo))
    base.paste(imagen, (0, 0), mascara_redondeada(imagen.width, imagen.height, radio, arriba, abajo))
    return base


def oscurecer_para_texto(imagen, fuerza=0.75, desde="izquierda"):
    """Degradado oscuro sobre la foto (más oscuro en el lado del texto) para que las
    letras blancas siempre se lean, sin importar la foto."""
    ancho, alto = imagen.size
    # Se calcula una sola fila (o columna) y se estira: es mucho más rápido que
    # recorrer todos los píxeles
    n = ancho if desde == "izquierda" else alto
    valores = []
    for i in range(n):
        t = 1 - i / n if desde == "izquierda" else i / n      # 1 = lado más oscuro
        valores.append(int(255 * fuerza * (0.25 + 0.75 * t ** 1.3)))
    tira = Image.new("L", (n, 1) if desde == "izquierda" else (1, n))
    tira.putdata(valores)
    capa = tira.resize((ancho, alto))
    negro = Image.new("RGB", (ancho, alto), (6, 22, 30))
    salida = imagen.copy()
    salida.paste(negro, (0, 0), capa)
    return salida


# ---------- Figuras suavizadas (reemplazan a los óvalos y líneas del Canvas) ----------
# El Canvas de Tkinter no suaviza los bordes de círculos, arcos ni líneas gruesas
# (se ven "con sierra"). Estas funciones los dibujan con Pillow al cuádruple de tamaño
# y los reducen, con fondo TRANSPARENTE (RGBA): se ponen en el Canvas con create_image
# sobre cualquier color o foto. Todas guardan su resultado en caché.
_AA = 4                                         # supermuestreo para figuras pequeñas


def _rgba(color, alfa=255):
    return _hex(color) + (alfa,)


def _reducir(im, ancho, alto):
    return im.resize((ancho, alto), Image.LANCZOS)


@lru_cache(maxsize=128)
def circulo(diametro, relleno, borde=None, grosor=0):
    """Círculo lleno (con borde opcional)."""
    D = diametro * _AA
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, D - 1, D - 1), fill=_rgba(relleno) if relleno else None,
              outline=_rgba(borde) if borde else None, width=grosor * _AA)
    return _reducir(im, diametro, diametro)


@lru_cache(maxsize=256)
def anillo(diametro, grosor, color_fondo, color, fraccion):
    """Anillo de progreso: aro gris completo y, encima, un arco de color que empieza
    arriba y avanza en el sentido del reloj hasta `fraccion` (0 a 1)."""
    D, G = diametro * _AA, grosor * _AA
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    caja = (0, 0, D - 1, D - 1)                     # Pillow dibuja el grosor hacia adentro
    d.ellipse(caja, outline=_rgba(color_fondo), width=G)
    if fraccion > 0:
        d.arc(caja, -90, -90 + 360 * min(1.0, fraccion), fill=_rgba(color), width=G)
        # Puntas redondas en los extremos del arco
        rc = (D - G) / 2
        for ang in (-90, -90 + 360 * min(1.0, fraccion)):
            x = D / 2 + rc * math.cos(math.radians(ang))
            y = D / 2 + rc * math.sin(math.radians(ang))
            d.ellipse((x - G / 2, y - G / 2, x + G / 2, y + G / 2), fill=_rgba(color))
    return _reducir(im, diametro, diametro)


@lru_cache(maxsize=256)
def barra(ancho, alto, color):
    """Barra horizontal con puntas redondas (como una línea gruesa con capstyle round)."""
    ancho = max(alto, ancho)
    W, H = ancho * _AA, alto * _AA
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, W - 1, H - 1), H // 2, fill=_rgba(color))
    return _reducir(im, ancho, alto)


@lru_cache(maxsize=128)
def barra_vertical(ancho, alto, color):
    """Igual que barra(), pero vertical (para la barra de desplazamiento)."""
    return barra(alto, ancho, color).rotate(90, expand=True)


@lru_cache(maxsize=64)
def sello(diametro, color, grosor_ext=5, grosor_int=2):
    """Sello del pasaporte: aro exterior grueso y aro interior punteado."""
    D = diametro * _AA
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ge, gi = max(1, grosor_ext) * _AA, max(1, grosor_int) * _AA
    d.ellipse((0, 0, D - 1, D - 1), outline=_rgba(color), width=ge)
    sep = D * 0.075                                 # el aro interior va un poco más adentro
    caja = (sep, sep, D - 1 - sep, D - 1 - sep)
    for inicio in range(0, 360, 12):                # trazos de 7° con 5° de separación
        d.arc(caja, inicio, inicio + 7, fill=_rgba(color), width=gi)
    return _reducir(im, diametro, diametro)


@lru_cache(maxsize=16)
def boton_reproducir(diametro, fondo, icono, pausa):
    """Botón redondo con el símbolo de reproducir (triángulo) o pausa (dos barras)."""
    D = diametro * _AA
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, D - 1, D - 1), fill=_rgba(fondo))
    k = D / 60                                      # medidas pensadas para un botón de 60 px
    if pausa:
        for x0 in (20, 33):
            d.rounded_rectangle((x0 * k, 17 * k, (x0 + 7) * k, 43 * k), 2 * k, fill=_rgba(icono))
    else:
        d.polygon([(23 * k, 16 * k), (23 * k, 44 * k), (45 * k, 30 * k)], fill=_rgba(icono))
    return _reducir(im, diametro, diametro)


# ---------- Confeti ----------
class Confeti:
    """Lluvia de papelitos de colores sobre la ventana `raiz` durante unos segundos.

    Usa una ventana sin bordes con un color "transparente" (solo funciona en Windows;
    en otros sistemas simplemente no se muestra). Los clics la atraviesan."""

    CLAVE = "#010203"                           # color que Windows vuelve invisible

    def __init__(self, raiz, colores, cantidad=90, duracion_ms=2600):
        self.raiz = raiz
        try:
            self.v = tk.Toplevel(raiz)
            self.v.overrideredirect(True)
            self.v.attributes("-transparentcolor", self.CLAVE)
            self.v.attributes("-topmost", True)
        except tk.TclError:
            return                              # el sistema no permite transparencia
        ancho, alto = raiz.winfo_width(), raiz.winfo_height()
        self.v.geometry(f"{ancho}x{alto}+{raiz.winfo_rootx()}+{raiz.winfo_rooty()}")
        self.c = tk.Canvas(self.v, width=ancho, height=alto, bg=self.CLAVE, highlightthickness=0)
        self.c.pack()
        self.alto = alto
        # Cada papelito: (id, velocidad x, velocidad y, balanceo)
        self.papeles = []
        for _ in range(cantidad):
            x, y = random.uniform(0, ancho), random.uniform(-alto * 0.6, -10)
            w, h = random.choice(((10, 6), (6, 10), (8, 8)))
            pid = self.c.create_rectangle(x, y, x + w, y + h, fill=random.choice(colores), width=0)
            self.papeles.append([pid, random.uniform(-1.2, 1.2), random.uniform(4, 8), random.uniform(0, 6.28)])
        self.cuadros = duracion_ms // 30
        self._paso(0)

    def _paso(self, i):
        try:
            if i >= self.cuadros:
                self.v.destroy()
                return
            for papel in self.papeles:
                pid, vx, vy, fase = papel
                papel[3] = fase + 0.25
                # Caen y se balancean de lado a lado
                self.c.move(pid, vx + 1.6 * math.sin(papel[3]), vy)
            self.raiz.after(30, lambda: self._paso(i + 1))     # en la ventana principal (ver animar)
        except tk.TclError:
            pass
