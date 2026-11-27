# =====================================================================
# Componentes/Transicion.py — fundido al cambiar de tema (claro, oscuro, alto contraste).
#
# Tkinter no puede animar colores de toda una pantalla. El truco:
#   1) se saca una "foto" de la ventana tal como se ve AHORA (tema anterior);
#   2) esa foto se pone encima, en una ventanita sin bordes del mismo tamaño;
#   3) debajo se rearma la pantalla con el tema nuevo (el visitante no lo ve);
#   4) la ventanita se va haciendo transparente (-alpha) hasta desaparecer.
# Resultado: el tema viejo se "derrite" en el nuevo. Si algo falla (por ejemplo, el
# sistema no permite capturar la pantalla), simplemente no hay animación.
# =====================================================================
import tkinter as tk

from PIL import ImageTk

try:
    from PIL import ImageGrab
except ImportError:                     # algunas instalaciones de Linux no lo traen
    ImageGrab = None

DURACION_MS = 450                       # cuánto dura el fundido
PASOS = 18                              # cuadros del fundido (~25 ms cada uno)


def _suavizar(t):
    """Curva "ease-in-out": empieza y termina lento (se ve más natural)."""
    return t * t * (3 - 2 * t)


def capturar(ventanas):
    """Foto de cada ventana visible tal como se ve ahora: [(ventana, imagen, x, y)].

    En Windows con la pantalla al 125 % o 150 %, Tkinter mide en píxeles "lógicos" y la
    captura sale en píxeles reales: se calcula esa escala y se corrige."""
    if ImageGrab is None or not ventanas:
        return []
    try:
        pantalla = ImageGrab.grab()     # pantalla principal completa
    except Exception as error:
        print(f"[AVISO] Sin animación de tema (no se pudo capturar la pantalla): {error}")
        return []
    fotos = []
    for v in ventanas:
        try:
            if not v.winfo_exists() or not v.winfo_viewable():
                continue
            v.update_idletasks()
            escala = pantalla.width / max(1, v.winfo_screenwidth())
            x, y = v.winfo_rootx(), v.winfo_rooty()
            w, h = v.winfo_width(), v.winfo_height()
            caja = (round(x * escala), round(y * escala), round((x + w) * escala), round((y + h) * escala))
            # Ventana fuera de la pantalla principal (otro monitor): sin animación para ella
            if caja[0] < 0 or caja[1] < 0 or caja[2] > pantalla.width or caja[3] > pantalla.height:
                continue
            foto = pantalla.crop(caja)
            if foto.size != (w, h):
                foto = foto.resize((w, h))
            fotos.append((v, foto, x, y))
        except tk.TclError:
            continue
    return fotos


def cubrir(raiz, fotos):
    """Pone cada foto encima de su ventana (ventanitas sin bordes). Devuelve la lista
    de ventanitas para desvanecerlas después con desvanecer()."""
    capas = []
    for _, foto, x, y in fotos:
        try:
            capa = tk.Toplevel(raiz)
            capa.overrideredirect(True)            # sin barra de título ni bordes
            capa.attributes("-topmost", True)
            capa.geometry(f"{foto.width}x{foto.height}+{x}+{y}")
            imagen = ImageTk.PhotoImage(foto)
            etiqueta = tk.Label(capa, image=imagen, bd=0, highlightthickness=0)
            etiqueta.image = imagen                # que Python no la borre de memoria
            etiqueta.pack()
            capas.append(capa)
        except tk.TclError:
            pass
    if capas:
        try:
            raiz.update()                          # que las capas se vean ANTES de cambiar los colores
        except tk.TclError:
            pass
    return capas


def desvanecer(raiz, capas, retraso=40):
    """Hace transparentes las capas poco a poco y luego las cierra."""
    if not capas:
        return
    espera = max(10, DURACION_MS // PASOS)

    def cerrar():
        for capa in capas:
            try:
                capa.destroy()
            except tk.TclError:
                pass

    def paso(i):
        try:
            opacidad = 1 - _suavizar(i / PASOS)
            for capa in capas:
                if capa.winfo_exists():
                    capa.attributes("-alpha", opacidad)
        except tk.TclError:
            cerrar()
            return
        if i < PASOS:
            raiz.after(espera, lambda: paso(i + 1))
        else:
            cerrar()

    raiz.after(retraso, lambda: paso(1))
