
import os
import tkinter as tk
import ttkbootstrap as ttk
import pygame


# ==========================================
# RUTAS
# ==========================================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_SONIDOS = os.path.join(BASE_DIR, "Style", "Sound")


def obtener_ruta_sonido(nombre_archivo):
    if not nombre_archivo:
        return None

    ruta = os.path.join(CARPETA_SONIDOS, nombre_archivo)
    return ruta if os.path.isfile(ruta) else None


# ==========================================
# REPRODUCTOR
# ==========================================

class Reproductor:

    def __init__(self, parent, ruta_audio, fuente=None):
        self.parent = parent
        self.ruta_audio = ruta_audio
        self.fuente = fuente

        self.duracion = 0
        self.posicion_inicio = 0
        self.reproduciendo = False
        self.pausado = False
        self.arrastrando = False

        self._after_id = None

    def formato_tiempo(self, segundos):
        segundos = max(0, int(segundos))
        return f"{segundos // 60:02}:{segundos % 60:02}"

    def construir(self):
        self.contenedor = ttk.Frame(self.parent)
        self.contenedor.pack(fill=tk.X, pady=(15, 5))

        ttk.Label(
            self.contenedor,
            text="Sonido del ave",
            font=self.fuente(12, True) if self.fuente else None
        ).pack(anchor="w", pady=(0, 8))

        if not self.ruta_audio or not os.path.isfile(self.ruta_audio):
            ttk.Label(
                self.contenedor,
                text="No hay un sonido disponible para esta ave.",
                bootstyle="secondary"
            ).pack(anchor="w")
            return

        try:
            sonido = pygame.mixer.Sound(self.ruta_audio)
            self.duracion = sonido.get_length()
            del sonido
        except Exception as e:
            print(f"[ERROR] No se pudo leer el audio: {e}")
            ttk.Label(
                self.contenedor,
                text="No se pudo cargar el sonido.",
                bootstyle="danger"
            ).pack(anchor="w")
            return

        controles = ttk.Frame(self.contenedor)
        controles.pack(fill=tk.X, pady=5)

        self.boton_play = ttk.Button(
            controles,
            text="▶ Reproducir",
            bootstyle="primary",
            command=self.pausar_reanudar
        )
        self.boton_play.pack(side=tk.LEFT, padx=(0, 5))

        ttk.Button(
            controles,
            text="■ Detener",
            bootstyle="secondary",
            command=self.detener
        ).pack(side=tk.LEFT)

        self.barra = ttk.Scale(
            self.contenedor,
            from_=0,
            to=max(self.duracion, 0.1),
            orient=tk.HORIZONTAL
        )
        self.barra.pack(fill=tk.X, pady=(8, 2))

        self.etiqueta_tiempo = ttk.Label(
            self.contenedor,
            text=f"00:00 / {self.formato_tiempo(self.duracion)}"
        )
        self.etiqueta_tiempo.pack(anchor="e")

        self.barra.bind(
            "<ButtonPress-1>",
            lambda event: self.iniciar_arrastre()
        )
        self.barra.bind(
            "<ButtonRelease-1>",
            lambda event: self.finalizar_arrastre()
        )

        ttk.Label(
            self.contenedor,
            text="Volumen"
        ).pack(anchor="w", pady=(10, 0))

        self.volumen = ttk.Scale(
            self.contenedor,
            from_=0,
            to=100,
            orient=tk.HORIZONTAL,
            command=self.cambiar_volumen
        )
        self.volumen.set(70)
        self.volumen.pack(fill=tk.X, pady=(3, 0))

        self.actualizar()

    def cambiar_volumen(self, valor):
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(float(valor) / 100)

    def reproducir(self, posicion=0):
        if not pygame.mixer.get_init():
            print("[ERROR] El mezclador de pygame no está inicializado.")
            return

        try:
            pygame.mixer.music.load(self.ruta_audio)
            pygame.mixer.music.set_volume(self.volumen.get() / 100)

            if posicion > 0:
                pygame.mixer.music.play(start=posicion)
            else:
                pygame.mixer.music.play()

            self.posicion_inicio = posicion
            self.reproduciendo = True
            self.pausado = False
            self.boton_play.configure(text="⏸ Pausar")

        except Exception as e:
            print(f"[ERROR] No se pudo reproducir el audio: {e}")

    def pausar_reanudar(self):
        if not pygame.mixer.get_init():
            return

        if not self.reproduciendo:
            self.reproducir(self.barra.get())
            return

        if self.pausado:
            pygame.mixer.music.unpause()
            self.pausado = False
            self.boton_play.configure(text="⏸ Pausar")
        else:
            self.posicion_inicio = self.obtener_posicion()
            pygame.mixer.music.pause()
            self.pausado = True
            self.boton_play.configure(text="▶ Reanudar")

    def obtener_posicion(self):
        if self.pausado:
            return self.posicion_inicio

        posicion = pygame.mixer.music.get_pos()

        if posicion < 0:
            return self.posicion_inicio

        return self.posicion_inicio + posicion / 1000

    def detener(self):
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()

        self.reproduciendo = False
        self.pausado = False
        self.posicion_inicio = 0

        self.boton_play.configure(text="▶ Reproducir")
        self.barra.set(0)
        self.etiqueta_tiempo.configure(
            text=f"00:00 / {self.formato_tiempo(self.duracion)}"
        )

    def iniciar_arrastre(self):
        self.arrastrando = True

    def finalizar_arrastre(self):
        self.arrastrando = False
        posicion = self.barra.get()

        if self.reproduciendo:
            self.reproducir(posicion)
        else:
            self.posicion_inicio = posicion
            self.etiqueta_tiempo.configure(
                text=f"{self.formato_tiempo(posicion)} / "
                     f"{self.formato_tiempo(self.duracion)}"
            )

    def actualizar(self):
        if not self.contenedor.winfo_exists():
            return

        if self.reproduciendo and not self.pausado:
            posicion = self.obtener_posicion()

            if posicion >= self.duracion:
                self.detener()

            elif not self.arrastrando:
                self.barra.set(posicion)
                self.etiqueta_tiempo.configure(
                    text=f"{self.formato_tiempo(posicion)} / "
                         f"{self.formato_tiempo(self.duracion)}"
                )

        self._after_id = self.contenedor.after(250, self.actualizar)
