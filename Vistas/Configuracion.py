# =====================================================================
# Vistas/Configuracion.py — pantallas de configuración del visitante.
#
# Contiene: el menú de configuración, las pantallas de accesibilidad y apariencia,
# los controles reutilizables (caja, selector, interruptor) y los botones de idioma
# y voz del encabezado.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import tkinter as tk

import Idiomas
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

    # ---------- Menú principal de Configuración ----------
    def vista_config(self):
        p = self.p
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=24)
        pagina.pack(fill="both", expand=True)
        tk.Label(pagina, text=self.t("settings_title"), bg=p["BG"], fg=p["TEXT"],
                 font=self.f(22, titulo=True)).pack(anchor="w", pady=(0, 18))
        opciones = [("👁  " + self.t("accessibility"), "config_accesibilidad"),
                    ("🎨  " + self.t("appearance"), "config_apariencia")]
        for texto, destino in opciones:
            self.boton(pagina, texto, lambda d=destino: self.ir(d), "primario", tam=14,
                       anchor="w", pady=18).pack(fill="x", pady=7)
        # Acceso del personal: pequeño y abajo a la derecha, para que el visitante no lo confunda
        self.boton(pagina, "🔒  " + self.t("admin_panel"), lambda: self.ir("admin_login"), "suave",
                   tam=10).pack(anchor="e", pady=(30, 0))

    # ---------- Controles reutilizables ----------
    def caja_config(self, titulo):
        """Página con botón Volver y una caja blanca con título. Devuelve la caja."""
        p = self.p
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=20)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back"), lambda: self.ir("config"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))
        caja = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=28, pady=22)
        caja.pack(fill="x")
        tk.Label(caja, text=titulo, bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(anchor="w", pady=(0, 10))
        return caja

    def etiqueta(self, caja, texto):
        """Subtítulo gris dentro de una caja de configuración."""
        tk.Label(caja, text=texto, bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(11, True)).pack(anchor="w", pady=(14, 6))

    def selector(self, parent, variable, opciones, comando):
        """Botones de opción grandes (para pantalla táctil)."""
        p = self.p
        fila = tk.Frame(parent, bg=p["SURFACE"])
        fila.pack(anchor="w")
        for valor, texto in opciones:
            sel = variable.get() == valor          # la opción elegida se pinta azul
            self.boton(fila, texto, lambda v=valor: (variable.set(v), comando()),
                       "primario" if sel else "suave", tam=11).pack(side="left", padx=(0, 8))

    def interruptor(self, parent, texto, variable, comando, descripcion=None):
        """Fila con título, descripción opcional y un botón SÍ/NO a la derecha."""
        p = self.p
        fila = tk.Frame(parent, bg=p["SURFACE"])
        fila.pack(fill="x", pady=10)
        textos = tk.Frame(fila, bg=p["SURFACE"])
        textos.pack(side="left", fill="x", expand=True)
        tk.Label(textos, text=texto, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(12, True),
                 anchor="w").pack(anchor="w")
        if descripcion:
            tk.Label(textos, text=descripcion, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                     anchor="w", justify="left", wraplength=480).pack(anchor="w")
        activo = variable.get()

        def alternar():
            variable.set(not variable.get())
            comando()

        self.boton(fila, self.t("on") if activo else self.t("off"), alternar,
                   "primario" if activo else "suave", tam=11, width=6).pack(side="right")

    # ---------- Pantallas de configuración ----------
    def vista_config_accesibilidad(self):
        """Idioma, tamaño del texto, alto contraste, narrador y subtítulos."""
        caja = self.caja_config("👁  " + self.t("accessibility"))
        self.etiqueta(caja, "🌐  " + self.t("lang_note"))
        self.selector(caja, self.v_lang, tuple(Idiomas.NOMBRES.items()), self.cambiar_config)
        self.etiqueta(caja, self.t("text_size"))
        self.selector(caja, self.v_escala,
                      (("1.0", self.t("normal")), ("1.25", self.t("large")), ("1.5", self.t("xlarge"))),
                      self.cambiar_config)
        self.interruptor(caja, self.t("contrast"), self.v_contraste, self.cambiar_config,
                         self.t("contrast_d"))
        self.interruptor(caja, self.t("narration"), self.v_narrar, self.cambiar_config,
                         self.t("narration_d"))
        self.boton(caja, self.t("test_voice"), lambda: self.hablar(self.t("test_voice_text"), True),
                   "suave", tam=10).pack(anchor="w", pady=(0, 6))
        self.interruptor(caja, self.t("subtitles"), self.v_subs, self.cambiar_config,
                         self.t("subtitles_d"))

    def vista_config_apariencia(self):
        """Tema claro u oscuro y botón para volver a los valores iniciales."""
        caja = self.caja_config("🎨  " + self.t("appearance"))
        self.etiqueta(caja, self.t("theme"))
        self.selector(caja, self.v_tema,
                      (("claro", "☀  " + self.t("light")), ("oscuro", "🌙  " + self.t("dark"))),
                      self.cambiar_config)
        if self.contraste:
            tk.Label(caja, text=self.t("theme_note"), bg=self.p["SURFACE"], fg=self.p["MUTED"],
                     font=self.f(10)).pack(anchor="w", pady=(10, 0))
        self.boton(caja, self.t("reset"), self.restablecer, "suave", tam=10).pack(anchor="e", pady=(20, 0))

    def vista_config_idioma(self):
        """Pantalla solo de idioma. Hoy no tiene botón en el menú (el idioma está en
        Accesibilidad y en el botón 🌐), pero se deja disponible: self.ir("config_idioma")."""
        caja = self.caja_config("🌐  " + self.t("language"))
        self.selector(caja, self.v_lang, tuple(Idiomas.NOMBRES.items()), self.cambiar_config)

    # ---------- Aplicar los cambios ----------
    def cambiar_config(self):
        """Lee todas las variables de configuración, las aplica y rearma la pantalla."""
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
        self.aplicar_tema()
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
        self.cambiar_config()
