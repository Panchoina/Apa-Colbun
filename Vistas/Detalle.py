# =====================================================================
# Vistas/Detalle.py — ficha de un ave.
#
# Contiene: carrusel de fotos, datos, lectura en voz alta, sonido y acceso a la trivia.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import time
import tkinter as tk

import Idiomas
from Config import INTERVALO_CARRUSEL_MIN, obtener_ruta_sonido
from Componentes.Reproductor import Reproductor
from Componentes.Widgets import Carrusel
from Negocio import Historial


class VistaDetalle:
    """Ficha de un ave: fotos a la izquierda y toda su información a la derecha."""

    def vista_ave(self):
        p, ave = self.p, self.ave_actual
        cont = self._scroll()                       # toda la ficha se puede desplazar
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=18)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back_birds"), lambda: self.ir("inicio"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))

        # Dos columnas del mismo ancho (uniform="d")
        columnas = tk.Frame(pagina, bg=p["BG"])
        columnas.pack(fill="both", expand=True)
        columnas.columnconfigure(0, weight=1, uniform="d")
        columnas.columnconfigure(1, weight=1, uniform="d")
        ancho_col = max(300, (self.app.winfo_width() - 56 - 28) // 2)

        # ---------- Izquierda: carrusel (foto de referencia + capturas de hoy) ----------
        # Se toma como máximo una captura cada INTERVALO_CARRUSEL_MIN minutos (ver Config.py)
        izq = tk.Frame(columnas, bg=p["BG"])
        izq.grid(row=0, column=0, sticky="n", padx=(0, 14))
        fotos_hoy = Historial.fotos_del_dia(ave["id"], minutos=INTERVALO_CARRUSEL_MIN)
        items = []
        if self.resolver_imagen(ave["imagen"]):
            items.append({"ruta": ave["imagen"], "leyenda": self.t("photo_ref")})
        for fila in fotos_hoy:
            items.append({"ruta": fila["urlimagen"],
                          "leyenda": f"{self.t('spotted_at')} {self.hora(fila['momento'])}"})
        if not items:                               # sin ninguna foto: se muestra un marcador
            items.append({"ruta": "", "leyenda": ""})
        tk.Label(izq, text=self.t("photos_today") if fotos_hoy else self.t("photo_one"), bg=p["BG"],
                 fg=p["TEXT"], font=self.f(12, True)).pack(anchor="w", pady=(0, 8))
        ancho_c = min(560, ancho_col)               # proporción 4:3, máximo 560 px de ancho
        self._carrusel = Carrusel(self, izq, items, ancho_c, int(ancho_c * 0.75))
        self._carrusel.marco.pack(anchor="w")
        if not fotos_hoy:
            tk.Label(izq, text=self.t("no_photos"), bg=p["BG"], fg=p["MUTED"], font=self.f(10),
                     wraplength=ancho_c, justify="left").pack(anchor="w", pady=(10, 0))

        # ---------- Derecha: nombre, datos, descripción y dato curioso ----------
        der = tk.Frame(columnas, bg=p["BG"])
        der.grid(row=0, column=1, sticky="nw", padx=(14, 0))
        envoltura = max(260, ancho_col - 20)
        tk.Label(der, text=ave["nombre"], bg=p["BG"], fg=p["TEXT"], font=self.f(22, titulo=True),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x")
        # Nombre científico y, si es distinto, el nombre con que se conoce en Chile
        subtitulo = ave["cientifico"]
        if ave["nombre_local"] and ave["nombre_local"].lower() != ave["nombre"].lower():
            subtitulo += f"   ·   {self.t('local_name')} {ave['nombre_local']}"
        tk.Label(der, text=subtitulo, bg=p["BG"], fg=p["MUTED"], font=self.f(10, italic=True),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(2, 12))
        # "Chips" de hábitat y alimentación
        for icono, clave, valor in (("🌿", "habitat", ave["habitat"]), ("🍽", "diet", ave["dieta"])):
            if valor:
                tk.Label(der, text=f"{icono}  {self.t(clave)}: {valor}", bg=p["HOVER"], fg=p["TEXT"],
                         font=self.f(10), padx=12, pady=6, wraplength=envoltura, justify="left",
                         anchor="w").pack(anchor="w", pady=2)
        tk.Label(der, text=ave["descripcion"], bg=p["BG"], fg=p["TEXT"], font=self.f(12),
                 wraplength=envoltura, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(14, 14))

        # Recuadro "¿Sabías que…?" con una franja de color a la izquierda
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

        # ---------- Lectura en voz alta (botón leer + pausar/continuar) ----------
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

        # ---------- Reproductor del canto del ave ----------
        # Recibe los textos "rp_*" del idioma actual sin el prefijo (rp_play -> play)
        sonido = tk.Frame(der, bg=p["SURFACE"], highlightthickness=1,
                          highlightbackground=p["BORDER"], padx=14, pady=8)
        sonido.pack(fill="x", pady=(0, 12))
        Reproductor(
            parent=sonido,
            ruta_audio=obtener_ruta_sonido(ave.get("audio", "")),
            fuente=self.f,
            on_play=lambda: self.subtitular(ave),
            textos={k[3:]: v for k, v in Idiomas.TEXTOS[self.lang].items() if k.startswith("rp_")},
            paleta=p
        ).construir()

        # ---------- Botón de la trivia ----------
        if ave["trivia"]:
            self.boton(der, self.t("quiz_btn"), lambda: self.ir("trivia", ave), "cta",
                       tam=12).pack(fill="x", pady=(4, 0))

    def subtitular(self, ave):
        """Accesibilidad: muestra un subtítulo cuando suena el canto (si está activado)."""
        if self.subtitulos:
            self.toast_msg(f"{self.t('caption_text')} {ave['nombre']}", 6000)
