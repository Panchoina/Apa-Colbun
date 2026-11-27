# =====================================================================
# Componentes/Reproductor.py — reproductor del canto de un ave.
#
# Diseño grande y amigable para pantalla táctil: botón redondo de reproducir/pausa,
# barra de progreso que se puede tocar o arrastrar y volumen con 5 barritas.
# Usa pygame.mixer (se inicia en Interfaz.py). La ruta del audio la resuelve
# Config.obtener_ruta_sonido antes de crear el reproductor.
# =====================================================================
import os
import tkinter as tk

import pygame
from PIL import ImageTk

from Componentes import Efectos

# Colores por defecto (la interfaz pasa su paleta, así respeta el tema elegido)
PALETA_BASE = dict(SURFACE="#FFFFFF", HOVER="#E8F5FA", PLACEHOLDER="#E3EAEE", BORDER="#D5DEE4",
                   ACCENT="#1E70B6", ON_ACCENT="#FFFFFF", CTA="#FF8031", TEXT="#2B2F33", MUTED="#5F6468")


# Caché de duraciones: leerla obliga a decodificar todo el mp3 (~20 ms)
_DURACIONES = {}   # ruta del audio -> duración en segundos


def precargar_duraciones(rutas):
    """Calcula de antemano la duración de cada audio (se llama en un hilo aparte al iniciar)."""
    for ruta in rutas:
        if ruta and ruta not in _DURACIONES and os.path.isfile(ruta):
            try:
                _DURACIONES[ruta] = pygame.mixer.Sound(ruta).get_length()
            except Exception:
                pass


class Reproductor:
    """Botón redondo de reproducir/pausa, barra de progreso gruesa que se puede tocar
    y volumen con 5 barritas (toca una para subir o bajar, 🔊 para silenciar)."""

    NIVELES = 5

    def __init__(self, parent, ruta_audio, fuente=None, on_play=None, textos=None, paleta=None,
                 compacto=False):
        # compacto=True: todo en UNA fila (título, reproducir, barra y volumen), como en el
        # diseño Canva de la ficha del ave. False: el diseño original en tres filas.
        self.compacto = compacto
        self.parent = parent
        self.ruta_audio = ruta_audio
        self.fuente = fuente
        # Se llama cada vez que empieza el sonido (para mostrar subtítulos).
        self.on_play = on_play
        self.textos = textos or {}
        self.p = dict(PALETA_BASE, **(paleta or {}))

        self.duracion = 0
        self.posicion_inicio = 0
        self.valor = 0.0              # posición mostrada en la barra
        self.reproduciendo = False
        self.pausado = False
        self.arrastrando = False
        self.nivel = 3                # volumen 0..5
        self._nivel_previo = 3

        self._after_id = None

    def tx(self, clave, defecto):
        return self.textos.get(clave, defecto)

    def f(self, tam, negrita=False):
        return self.fuente(tam, negrita) if self.fuente else ("Segoe UI", tam, "bold" if negrita else "normal")

    def formato_tiempo(self, segundos):
        segundos = max(0, int(segundos))
        return f"{segundos // 60:02}:{segundos % 60:02}"

    # ---------- construcción ----------
    def construir(self):
        p = self.p
        self.contenedor = tk.Frame(self.parent, bg=p["SURFACE"])
        self.contenedor.pack(fill=tk.X)
        self.contenedor.bind("<Destroy>", self._al_destruir)

        lado = tk.LEFT if self.compacto else tk.TOP     # en compacto, todo va en una fila
        titulo = tk.Label(self.contenedor, text=("🐦 " if self.compacto else "🐦  ") + self.tx("hear", "Hear its call"),
                          bg=p["SURFACE"], fg=p.get("TITULO", p["TEXT"]), font=self.f(12, True),
                          wraplength=90 if self.compacto else 0, justify="left")
        if self.compacto:
            titulo.pack(side=lado, padx=(0, 12))
        else:
            titulo.pack(anchor="w", pady=(0, 8))

        if not self.ruta_audio or not os.path.isfile(self.ruta_audio):
            tk.Label(self.contenedor, text=self.tx("nosound", "No sound available for this bird yet."),
                     bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10)).pack(anchor="w")
            return

        try:
            # Leer la duración obliga a decodificar todo el mp3 (~20 ms): se guarda en caché
            # para que abrir de nuevo la misma ave sea instantáneo.
            if self.ruta_audio not in _DURACIONES:
                sonido = pygame.mixer.Sound(self.ruta_audio)
                _DURACIONES[self.ruta_audio] = sonido.get_length()
                del sonido
            self.duracion = _DURACIONES[self.ruta_audio]
        except Exception as e:
            print(f"[ERROR] No se pudo leer el audio: {e}")
            tk.Label(self.contenedor, text=self.tx("noload", "The sound could not be loaded."),
                     bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10)).pack(anchor="w")
            return

        fila = tk.Frame(self.contenedor, bg=p["SURFACE"])
        fila.pack(side=lado, fill=tk.X, expand=self.compacto)

        # Botón redondo grande de reproducir / pausa
        self.boton = tk.Canvas(fila, width=68, height=68, bg=p["SURFACE"], highlightthickness=0,
                               cursor="hand2")
        self.boton.pack(side=tk.LEFT)
        self.boton._voz = self.tx("play", "Play").replace("▶", "").strip()
        self.boton.bind("<Button-1>", lambda e: self.pausar_reanudar())
        self.boton.bind("<Enter>", lambda e: self._pintar_boton(True), add="+")
        self.boton.bind("<Leave>", lambda e: self._pintar_boton(False), add="+")

        centro = tk.Frame(fila, bg=p["SURFACE"])
        centro.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(14, 0))
        self.barra = tk.Canvas(centro, height=30, bg=p["SURFACE"], highlightthickness=0, cursor="hand2",
                               width=120 if self.compacto else 380)
        self.barra.pack(fill=tk.X)
        self.barra.bind("<Configure>", lambda e: self._pintar_barra())
        self.barra.bind("<ButtonPress-1>", self._barra_presionada)
        self.barra.bind("<B1-Motion>", self._barra_arrastrada)
        self.barra.bind("<ButtonRelease-1>", self._barra_soltada)
        fila_t = tk.Frame(centro, bg=p["SURFACE"])
        fila_t.pack(fill=tk.X)
        self.etiqueta_tiempo = tk.Label(fila_t, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                                        text=f"00:00 / {self.formato_tiempo(self.duracion)}")
        self.etiqueta_tiempo.pack(side=tk.LEFT)
        tk.Button(fila_t, text=self.tx("stop", "■ Stop"), command=self.detener, bg=p["HOVER"],
                  fg=p["TEXT"], relief="flat", bd=0, cursor="hand2", font=self.f(9, True),
                  padx=10, pady=2, activebackground=p["PLACEHOLDER"]).pack(side=tk.RIGHT)

        # Volumen: altavoz + 5 barritas
        vol = tk.Frame(self.contenedor, bg=p["SURFACE"])
        if self.compacto:
            vol.pack(side=lado, padx=(14, 0))
        else:
            vol.pack(fill=tk.X, pady=(12, 0))
        self.boton_mute = tk.Button(vol, text="🔊", command=self.silenciar, bg=p["HOVER"], fg=p["TEXT"],
                                    relief="flat", bd=0, cursor="hand2", font=self.f(14), padx=10, pady=4,
                                    activebackground=p["PLACEHOLDER"])
        self.boton_mute.pack(side=tk.LEFT)
        self.barritas = tk.Canvas(vol, width=150, height=38, bg=p["SURFACE"], highlightthickness=0,
                                  cursor="hand2")
        self.barritas.pack(side=tk.LEFT, padx=(12, 0))
        self.barritas._voz = self.tx("volume", "Volume")
        self.barritas.bind("<Button-1>", self._barritas_click)
        self.barritas.bind("<B1-Motion>", self._barritas_click)
        if not self.compacto:                           # en compacto no cabe la palabra "Volumen"
            tk.Label(vol, text=self.tx("volume", "Volume"), bg=p["SURFACE"], fg=p["MUTED"],
                     font=self.f(10)).pack(side=tk.LEFT, padx=(12, 0))

        self._pintar_boton()
        self._pintar_barritas()
        self.actualizar()

    # ---------- dibujo ----------
    def _pintar_boton(self, hover=False):
        p = self.p
        c = self.boton
        c.delete("all")
        # Botón redondo suavizado: azul (naranja al pasar el mouse) con reproducir o pausa
        pausa = self.reproduciendo and not self.pausado
        self._foto_boton = ImageTk.PhotoImage(Efectos.boton_reproducir(
            60, p["CTA"] if hover else p["ACCENT"], "#2B2F33" if hover else "#FFFFFF", pausa))
        c.create_image(34, 34, image=self._foto_boton)

    def _pintar_barra(self):
        p = self.p
        c = self.barra
        c.delete("all")
        ancho = max(c.winfo_width(), 120)
        r, cy = 12, 15
        frac = 0 if self.duracion <= 0 else min(max(self.valor / self.duracion, 0), 1)
        x = r + frac * (ancho - 2 * r)
        # Pista gris, avance azul y perilla blanca: todo como imágenes suavizadas
        fotos = self._fotos_barra = [
            ImageTk.PhotoImage(Efectos.barra(ancho - 12, 12, p["PLACEHOLDER"])),
            ImageTk.PhotoImage(Efectos.barra(max(12, int(x)), 12, p["ACCENT"])) if frac > 0 else None,
            ImageTk.PhotoImage(Efectos.circulo(24, "#FFFFFF", p["ACCENT"], 3)),
        ]
        c.create_image(6, cy, anchor="w", image=fotos[0])
        if fotos[1]:
            c.create_image(6, cy, anchor="w", image=fotos[1])
        c.create_image(x, cy, image=fotos[2])

    def _pintar_barritas(self):
        p = self.p
        c = self.barritas
        c.delete("all")
        for i in range(self.NIVELES):
            alto = 10 + i * 6
            x = 4 + i * 29
            activo = i < self.nivel
            c.create_rectangle(x, 36 - alto, x + 22, 36, fill=p["ACCENT"] if activo else p["PLACEHOLDER"],
                               outline="")
        self.boton_mute.configure(text="🔇" if self.nivel == 0 else ("🔉" if self.nivel < 3 else "🔊"))

    # ---------- interacción ----------
    def _valor_en_x(self, x):
        """Segundo del audio que corresponde a la posición x (en píxeles) de la barra."""
        ancho = max(self.barra.winfo_width(), 120)
        frac = (x - 12) / max(1, ancho - 24)
        return min(max(frac, 0), 1) * self.duracion

    def _barra_presionada(self, e):
        self.arrastrando = True
        self.valor = self._valor_en_x(e.x)
        self._pintar_barra()

    def _barra_arrastrada(self, e):
        if self.arrastrando:
            self.valor = self._valor_en_x(e.x)
            self._pintar_barra()
            self._texto_tiempo(self.valor)

    def _barra_soltada(self, e):
        if not self.arrastrando:
            return
        self.arrastrando = False
        self.valor = self._valor_en_x(e.x)
        # Si estaba sonando, salta a ese punto; si no, empezará desde ahí al reproducir
        if self.reproduciendo:
            self.reproducir(self.valor)
        else:
            self.posicion_inicio = self.valor
        self._pintar_barra()
        self._texto_tiempo(self.valor)

    def _barritas_click(self, e):
        # Cada barrita mide 29 px: se calcula cuál se tocó (1 a 5)
        nivel = min(self.NIVELES, max(0, int((e.x - 2) // 29) + 1))
        if nivel == self.nivel and nivel == 1:      # tocar otra vez la primera = silencio
            nivel = 0
        self.cambiar_volumen(nivel)

    def silenciar(self):
        if self.nivel > 0:
            self._nivel_previo = self.nivel
            self.cambiar_volumen(0)
        else:
            self.cambiar_volumen(self._nivel_previo or 3)

    def cambiar_volumen(self, nivel):
        self.nivel = int(nivel)
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.nivel / self.NIVELES)
        self._pintar_barritas()

    def _texto_tiempo(self, posicion):
        self.etiqueta_tiempo.configure(
            text=f"{self.formato_tiempo(posicion)} / {self.formato_tiempo(self.duracion)}")

    # ---------- reproducción ----------
    def reproducir(self, posicion=0):
        if not pygame.mixer.get_init():
            print("[ERROR] El mezclador de pygame no está inicializado.")
            return

        try:
            pygame.mixer.music.load(self.ruta_audio)
            pygame.mixer.music.set_volume(self.nivel / self.NIVELES)

            if posicion > 0:
                pygame.mixer.music.play(start=posicion)
            else:
                pygame.mixer.music.play()

            self.posicion_inicio = posicion
            self.reproduciendo = True
            self.pausado = False
            self._pintar_boton()
            if self.on_play:
                self.on_play()

        except Exception as e:
            print(f"[ERROR] No se pudo reproducir el audio: {e}")

    def pausar_reanudar(self):
        if not pygame.mixer.get_init():
            return

        if not self.reproduciendo:
            self.reproducir(self.valor)
            return

        if self.pausado:
            pygame.mixer.music.unpause()
            self.pausado = False
        else:
            self.posicion_inicio = self.obtener_posicion()
            pygame.mixer.music.pause()
            self.pausado = True
        self._pintar_boton()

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
        self.valor = 0.0
        self._pintar_boton()
        self._pintar_barra()
        self._texto_tiempo(0)

    def actualizar(self):
        if not self.contenedor.winfo_exists():
            return

        if self.reproduciendo and not self.pausado:
            posicion = self.obtener_posicion()

            if posicion >= self.duracion:
                self.detener()

            elif not self.arrastrando:
                self.valor = posicion
                self._pintar_barra()
                self._texto_tiempo(posicion)

        self._after_id = self.contenedor.after(250, self.actualizar)

    def _al_destruir(self, e):
        """Al salir de la ficha del ave, el sonido se detiene."""
        # Se cancela el refresco pendiente: si quedara programado sobre un widget ya
        # destruido, Tkinter podría terminar llamando a otra función (ver Efectos.animar)
        if e.widget is self.contenedor and self._after_id:
            try:
                self.contenedor.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if e.widget is self.contenedor and self.reproduciendo and pygame.mixer.get_init():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
