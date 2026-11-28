# =====================================================================
# Vistas/Configuracion.py — pantallas de configuración del visitante.
#
# Contiene (diseño Figma): una sola página con 8 tarjetas (idioma, tamaño del texto,
# narrador, voz del narrador, alto contraste, tema, subtítulos y cámara en vivo), los botones de idioma y voz del
# encabezado y cambiar_config(), que aplica cualquier cambio.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import tkinter as tk

from PIL import ImageTk

import Estilo
import Idiomas
from Componentes import Efectos, Transicion
from Config import VOZ_INICIAL
from Negocio.Aves import aplicar_idioma_catalogo


class VistaConfiguracion:
    """Preferencias del visitante. Todo cambio pasa por cambiar_config()."""

    # ---------- Botones del encabezado ----------
    def alternar_idioma(self):
        """Botón 🌐: cambia entre español e inglés."""
        if self.vista == "admin_edit" and not self._puede_salir():
            return                                  # no perder una edición sin guardar
        self.v_lang.set("en" if self.lang == "es" else "es")
        self.cambiar_config()

    def alternar_voz(self):
        """Botón de voz: enciende o apaga el narrador."""
        if self.vista == "admin_edit" and not self._puede_salir():
            return
        self.narrar = not self.narrar
        self.v_narrar.set(self.narrar)
        self.construir()
        if self.narrar:
            self.hablar(self.t("voice_hello"))
        else:
            self.narrador.callar()

    # ---------- Página de Configuración (diseño Figma) ----------
    def vista_config(self):
        """Una sola página con 8 tarjetas: idioma, tamaño del texto, narrador, voz del narrador, alto contraste,
        tema, subtítulos y cámara en vivo. Abajo, "Restablecer valores" y el acceso del personal."""
        p = self.p
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=32, pady=20)
        pagina.pack(fill="both", expand=True)
        tk.Label(pagina, text=self.t("settings_title"), bg=p["BG"], fg=p["TITULO"],
                 font=self.f(26, titulo=True)).pack(anchor="w")
        tk.Label(pagina, text=self.t("settings_sub"), bg=p["BG"], fg=p["MUTED"],
                 font=self.f(11, True)).pack(anchor="w", pady=(0, 10))

        cambiar = self.cambiar_config
        escalas = (("1.0", "A", 10), ("1.25", "A", 13), ("1.5", "A", 16))
        tarjetas = [
            (p["C1"], "🌐", self.t("language"), self.t("lang_d"),
             lambda f, bg: self.segmentado(f, self.v_lang, tuple(Idiomas.NOMBRES.items()), cambiar, bg)),
            (p["C2"], "Aa", self.t("text_size"), self.t("text_size_d"),
             lambda f, bg: self._tamanos(f, escalas, bg)),
            (p["C3"], "🔊", self.t("narration"), self.t("narration_d"),
             lambda f, bg: self._fila_con(f, bg, self.interruptor_movil(f, self.v_narrar, cambiar, bg),
                                          self.pildora(f, self.t("test_voice"),
                                                       lambda: self.hablar(self.t("test_voice_text"), True),
                                                       p["HOVER"], p["TITULO"], bg, tam=10, padx=12, pady=6))),
            # Voz del narrador: mujer u hombre (al elegir, se escucha una muestra)
            (p["C3"], "🗣", self.t("voice_type"), self.t("voice_type_d"),
             lambda f, bg: self.segmentado(f, self.v_voz, (("mujer", self.t("voice_female")),
                                                           ("hombre", self.t("voice_male"))), cambiar, bg)),
            (Estilo.AMARILLO, "◐", self.t("contrast"), self.t("contrast_d"),
             lambda f, bg: self.interruptor_movil(f, self.v_contraste, cambiar, bg)),
            (p["ACCENT"], "☾", self.t("theme"), self.t("theme_note") if self.contraste else self.t("theme_d"),
             lambda f, bg: self.segmentado(f, self.v_tema, (("claro", "☀ " + self.t("light")),
                                                            ("oscuro", "☾ " + self.t("dark"))), cambiar, bg)),
            (Estilo.GRIS, "CC", self.t("subtitles"), self.t("subtitles_d"),
             lambda f, bg: self.interruptor_movil(f, self.v_subs, cambiar, bg)),
        ]
        # Última tarjeta: la cámara en vivo ya no está en el menú, así que se abre desde aquí
        # (si la ventana se cerró se vuelve a abrir; si está abierta, se trae al frente)
        tarjetas.append(
            (p["CTA"], "▶", self.t("live_card"), self.t("live_card_d"),
             lambda f, bg: self.pildora(f, self.t("live_open_btn"), self.abrir_camara, p["CTA"], p["ON_CTA"],
                                        bg, tam=11, padx=16, pady=7)))

        grilla = tk.Frame(pagina, bg=p["BG"])
        grilla.pack(fill="x")
        # Con texto grande (o ventana angosta) van 2 tarjetas por fila: así caben los controles
        cols = 2 if self._compacto else 3
        total = max(780, self.app.winfo_width() - 14 - 64)
        ins = int(24 * 0.3) + 2
        ancho = (total - (cols - 1) * 14) // cols - 16 - 2 * ins   # interior de cada tarjeta
        cajas = []
        for k, (color, icono, titulo, desc, control) in enumerate(tarjetas):
            # El alto NO es fijo: cada tarjeta crece con su texto (antes medían 204 px y, con
            # letra grande, el texto tapaba los botones). Abajo se igualan las de cada fila.
            marco, caja = self.tarjeta_redonda(grilla, radio=24, pad=(18, 16))
            marco.grid(row=k // cols, column=k % cols, padx=(0, 14) if k % cols < cols - 1 else 0,
                       pady=(0, 6), sticky="nw")
            tk.Frame(caja, bg=p["SURFACE"], width=ancho - 36, height=1).pack(anchor="w")   # ancho mínimo
            circulo = tk.Canvas(caja, width=50, height=50, bg=p["SURFACE"], highlightthickness=0)
            foto = ImageTk.PhotoImage(Efectos.circulo(50, color))
            circulo._foto = foto
            circulo.create_image(25, 25, image=foto)
            circulo.create_text(25, 25, text=icono, fill="#FFFFFF", font=(self.fuentes["texto"], 15, "bold"))
            circulo.pack(anchor="w")
            tk.Label(caja, text=titulo, bg=p["SURFACE"], fg=p["TITULO"], font=self.f(14, True),
                     wraplength=ancho - 40, justify="left").pack(anchor="w", pady=(8, 0))
            tk.Label(caja, text=desc, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(9), wraplength=ancho - 40,
                     justify="left").pack(anchor="w")
            # Espacio entre el texto y el control (el control queda siempre abajo y visible)
            control(caja, p["SURFACE"]).pack(side="bottom", anchor="w", pady=(12, 0))
            cajas.append(caja)

        # Todas las tarjetas del mismo ancho y, en cada fila, del alto de la más alta
        grilla.update_idletasks()
        ancho_max = max(c.winfo_reqwidth() for c in cajas)
        for fila in range(0, len(cajas), cols):
            grupo = cajas[fila:fila + cols]
            alto = max(204, max(c.winfo_reqheight() for c in grupo))
            for c in grupo:
                c.configure(width=ancho_max, height=alto)
                c.pack_propagate(False)

        pie = tk.Frame(pagina, bg=p["BG"])
        pie.pack(fill="x", pady=(14, 0))
        self.pildora(pie, "↺  " + self.t("reset"), self.restablecer, p["HOVER"], p["TITULO"], p["BG"], tam=11,
                     padx=18, pady=9).pack(side="left")
        # Acceso del personal: pequeño y abajo a la derecha, para que el visitante no lo confunda
        acceso = tk.Label(pie, text="🔒  " + self.t("admin_panel"), bg=p["BG"], fg=p["MUTED"],
                          font=self.f(10, True), cursor="hand2")
        acceso.pack(side="right")
        acceso.bind("<Button-1>", lambda e: self.ir("admin_login"))

    def _fila_con(self, parent, fondo, *widgets):
        """Pone varios controles uno al lado del otro (por ejemplo, interruptor + botón)."""
        fila = tk.Frame(parent, bg=fondo)
        for w in widgets:
            w.pack(in_=fila, side="left", padx=(0, 10))
            tk.Misc.tkraise(w, fila)              # que quede delante del marco (Canvas.lift es otra cosa)
        return fila

    def _tamanos(self, parent, escalas, fondo):
        """Tres "A" de distinto tamaño para elegir el tamaño del texto."""
        p = self.p
        fila = tk.Frame(parent, bg=fondo)
        for valor, letra, tam in escalas:
            elegido = self.v_escala.get() == valor
            self.pildora(fila, letra, lambda v=valor: (self.v_escala.set(v), self.cambiar_config()),
                         p["ACCENT"] if elegido else p["HOVER"], p["ON_ACCENT"] if elegido else p["TITULO"],
                         fondo, tam=tam, padx=14, pady=4).pack(side="left", padx=(0, 6))
        return fila

    def etiqueta(self, caja, texto):
        """Subtítulo gris dentro de una caja (lo usa el panel de detección)."""
        tk.Label(caja, text=texto, bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(11, True)).pack(anchor="w", pady=(14, 6))

    # Las antiguas pantallas de Accesibilidad / Apariencia / Idioma ahora son parte de la
    # misma página (se dejan los nombres por si algún botón todavía navega a ellas)
    def vista_config_accesibilidad(self):
        self.vista_config()

    def vista_config_apariencia(self):
        self.vista_config()

    def vista_config_idioma(self):
        self.vista_config()

    # ---------- Aplicar los cambios ----------
    def cambiar_config(self):
        """Lee todas las variables de configuración, las aplica y rearma la pantalla."""
        # ¿Cambia el tema (claro, oscuro o alto contraste)? Entonces se anima con un fundido:
        # se fotografía la pantalla ANTES de cambiar los colores (ver Componentes/Transicion.py)
        antes = "contraste" if self.contraste else ("oscuro" if self.tema == "oscuro" else "normal")
        despues = ("contraste" if self.v_contraste.get()
                   else ("oscuro" if self.v_tema.get() == "oscuro" else "normal"))
        capas = []
        if antes != despues:
            ventanas = [self.app] + ([self._ventana_cam] if self.camara_abierta() else [])
            capas = Transicion.cubrir(self.app, Transicion.capturar(ventanas))

        nuevo = self.v_lang.get()
        if nuevo != self.lang:
            # Cambio de idioma: textos de las aves, trivia nueva y se calla la voz anterior
            self.lang = nuevo
            aplicar_idioma_catalogo(nuevo)
            self.trivia = None
            self.narrador.callar()
        self.lang = nuevo
        self.escala = float(self.v_escala.get())
        self.tema = self.v_tema.get()
        self.contraste = self.v_contraste.get()
        self.narrar = self.v_narrar.get()
        self.subtitulos = self.v_subs.get()
        voz = self.v_voz.get()
        if voz != self.voz:
            self.voz = voz
            self.narrador.cambiar_voz(voz)
            # Muestra de la voz nueva (aunque el narrador esté apagado: el visitante la eligió)
            self.app.after(60, lambda: self.hablar(self.t("test_voice_text"), True))
        self.aplicar_tema()
        if capas:
            # Debajo de la foto se rearma todo con el tema nuevo y luego la foto se desvanece
            def rearmar():
                self.construir()
                self.refrescar_camara()
                self.app.update_idletasks()
                Transicion.desvanecer(self.app, capas)
            self.app.after(10, rearmar)
            return
        self.app.after(10, self.construir)   # reconstruye fuera del callback del widget
        self.app.after(10, self.refrescar_camara)   # la ventana de la cámara también cambia

    def restablecer(self):
        """Vuelve todas las preferencias del visitante a sus valores iniciales."""
        self.v_lang.set(Idiomas.IDIOMA_INICIAL)
        self.v_escala.set("1.0")
        self.v_tema.set("claro")
        self.v_contraste.set(False)
        self.v_narrar.set(False)
        self.v_subs.set(False)
        self.v_voz.set(VOZ_INICIAL)
        self.cambiar_config()
