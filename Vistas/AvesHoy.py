# =====================================================================
# Vistas/AvesHoy.py — pantalla "Aves de hoy".
#
# Contiene (diseño Figma): banda blanca con la fecha, una fila de chips con datos del
# día y una tarjeta por especie avistada hoy (foto, última hora, cuántas veces). Se actualiza sola si llega un avistamiento.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import datetime
import tkinter as tk

from PIL import ImageTk

import Estilo
from Componentes import Efectos

from Negocio import Historial

# Cada cuántos milisegundos se revisa si hay avistamientos nuevos
REFRESCO_MS = 20000


# Filtro de periodo: (clave en Historial, texto del botón)
PERIODOS = (("hoy", "period_today"), ("semana", "period_week"), ("mes", "period_month"), ("anio", "period_year"))


class VistaAvesHoy:
    """Resumen de los avistamientos del día (o de la semana, el mes o el año, según el filtro)."""

    def _periodo(self):
        return getattr(self, "periodo_aves", "hoy")

    def cambiar_periodo(self, periodo):
        """Botones del filtro: cambia el periodo y rearma la pantalla."""
        if periodo == self._periodo():
            return
        self.periodo_aves = periodo
        self.construir()

    def _filtro_periodo(self, parent, fondo):
        """Fila de píldoras Hoy · Esta semana · Este mes · Este año (la elegida en azul)."""
        p = self.p
        fila = tk.Frame(parent, bg=fondo)
        actual = self._periodo()
        for clave, texto in PERIODOS:
            elegido = clave == actual
            self.pildora(fila, self.t(texto), lambda c=clave: self.cambiar_periodo(c),
                         p["ACCENT"] if elegido else p["SURFACE"], p["ON_ACCENT"] if elegido else p["TITULO"],
                         fondo, tam=11, padx=16, pady=7,
                         borde=None if elegido else p["BORDER"]).pack(side="left", padx=(0, 8))
        return fila

    def _textos_periodo(self):
        """(título de la banda, subtítulo) según el periodo elegido."""
        periodo = self._periodo()
        hoy = datetime.date.today()
        if periodo == "hoy":
            # Fecha escrita según el idioma ("Jueves 6 de noviembre" / "Thursday, November 6")
            dia, mes = self.t("dias")[hoy.weekday()], self.t("meses")[hoy.month - 1]
            fecha = f"{dia}, {mes} {hoy.day}" if self.lang == "en" else f"{dia.capitalize()} {hoy.day} de {mes}"
            return self.t("today_title"), f"{fecha}  ·  {self.t('today_sub')}"
        desde, hasta = Historial.rango_periodo(periodo)
        meses = self.t("meses")
        if periodo == "semana":
            if self.lang == "en":
                rango = f"{meses[desde.month - 1]} {desde.day} – {meses[hasta.month - 1]} {hasta.day}"
            elif desde.month == hasta.month:
                rango = f"Del {desde.day} al {hasta.day} de {meses[hasta.month - 1]}"
            else:
                rango = f"Del {desde.day} de {meses[desde.month - 1]} al {hasta.day} de {meses[hasta.month - 1]}"
        elif periodo == "mes":
            rango = f"{meses[hasta.month - 1].capitalize()} {hasta.year}"
        else:
            rango = str(hasta.year)
        clave = {"semana": "week", "mes": "month", "anio": "year"}[periodo]
        return self.t("period_title_" + clave), f"{rango}  ·  {self.t('period_sub_' + clave)}"

    def vista_historial(self):
        p = self.p
        periodo = self._periodo()
        # Avistamientos del periodo (base de datos + fotos de la carpeta Capturas)
        filas = Historial.obtener_avistamientos(periodo, forzar=True)
        self._n_historial = len(filas)

        # Un elemento por especie, con su ave del catálogo
        resumen = []
        for r in Historial.resumir_por_ave(filas):
            ave = self.ave_por_id(r["id_ave"])
            if ave:
                resumen.append(dict(r, ave=ave))

        titulo, subtitulo = self._textos_periodo()

        # ---------- Sin avistamientos: filtro arriba y mensaje centrado ----------
        if not resumen:
            self._desplazable = None
            arriba = tk.Frame(self.contenido, bg=p["BG"], padx=24, pady=20)
            arriba.pack(fill="x")
            self._filtro_periodo(arriba, p["BG"]).pack(anchor="w")
            centro = tk.Frame(self.contenido, bg=p["BG"])
            centro.pack(expand=True)
            cargando = self._hist_cargando = not Historial.periodo_listo(periodo)
            tk.Label(centro, text="🔭", bg=p["BG"], font=self.f(54)).pack()
            if cargando:
                texto_titulo = self.t("period_loading")
            else:
                texto_titulo = self.t("empty_title") if periodo == "hoy" else self.t("period_empty")
            tk.Label(centro, text=texto_titulo, bg=p["BG"], fg=p["TEXT"],
                     font=self.f(18, titulo=True)).pack(pady=(8, 4))
            if not cargando:
                tk.Label(centro, text=self.t("empty_text"), bg=p["BG"], fg=p["MUTED"],
                         font=self.f(12)).pack(pady=(0, 14))
                self.pildora(centro, self.t("open_live"), self.abrir_camara, p["CTA"], p["ON_CTA"], p["BG"],
                             tam=12, padx=20, pady=10).pack()
            # Mientras la base no responde se revisa seguido; después, cada REFRESCO_MS
            self._job_vista = self.app.after(400 if cargando else REFRESCO_MS, self._refrescar_historial)
            return

        self._hist_cargando = not Historial.periodo_listo(periodo)
        # ---------- Con avistamientos (diseño Figma): banda blanca + filtro + chips + tarjetas ----------
        extra, _ = self._pagina_con_grilla(
            resumen, self.tarjeta_avistamiento, None, None, minimo=230,
            portada=lambda parent, ancho: self._banda_hoy(parent, ancho, subtitulo, titulo))

        self._filtro_periodo(extra, p["BG"]).pack(anchor="w", pady=(0, 8))

        # ---------- Datos curiosos del periodo: chips con un círculo de color ----------
        chips = [("🔭", f"{len(filas)} {self.t('sightings')}", p["C3"]),
                 ("🍃", f"{len(resumen)} {self.t('different_species')}", p["C2"])]
        pico = Historial.hora_pico(filas)                  # hora con más avistamientos
        if pico is not None:
            chips.append(("🕒", f"{self.t('busiest')}: {self.hora_redonda(pico)}", p["C1"]))
        mas = max(resumen, key=lambda r: r["veces"])        # especie más vista
        if len(resumen) > 1 or mas["veces"] > 1:
            chips.append(("★", f"{self.t('most_seen')}: {mas['ave']['nombre']}", Estilo.AMARILLO))
        fila = tk.Frame(extra, bg=p["BG"])
        fila.pack(fill="x", pady=(4, 0))
        for icono, texto, color in chips:
            self.chip(fila, icono, texto, color).pack(side="left", padx=(0, 10))
        self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)

    def _refrescar_historial(self):
        """Si llegó un avistamiento nuevo mientras el visitante mira, se actualiza solo."""
        self._job_vista = None
        if self.vista != "historial":
            return
        periodo = self._periodo()
        if not Historial.periodo_listo(periodo):
            self._job_vista = self.app.after(400, self._refrescar_historial)    # la base aún no responde
        elif len(Historial.obtener_avistamientos(periodo, forzar=True)) != self._n_historial \
                or getattr(self, "_hist_cargando", False):
            self.construir()
        else:
            self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)

    def _banda_hoy(self, parent, ancho, subtitulo, titulo=None):
        """Banda blanca redondeada: medalla verde con un ave, "HOY EN EL HUMEDAL" y la fecha."""
        p = self.p
        marco = tk.Frame(parent, bg=p["BG"], padx=16, pady=14)
        ins = int(26 * 0.3) + 2
        c, dentro = self.tarjeta_redonda(marco, radio=26, pad=(18, 12), ancho=ancho - 32 - 16 - 2 * ins - 36,
                                         alto=100)
        c.pack()
        icono = ImageTk.PhotoImage(Efectos.medalla_ave(66, p["C2"], p["SURFACE"]))
        etiqueta = tk.Label(dentro, image=icono, bg=p["SURFACE"])
        etiqueta.image = icono
        etiqueta.pack(side="left", padx=(0, 18))
        textos = tk.Frame(dentro, bg=p["SURFACE"])
        textos.pack(side="left")
        tk.Label(textos, text=titulo or self.t("today_title"), bg=p["SURFACE"], fg=p["TITULO"],
                 font=self.f(24, titulo=True)).pack(anchor="w")
        tk.Label(textos, text=subtitulo, bg=p["SURFACE"], fg=p["ACCENT"], font=self.f(11, True)).pack(anchor="w")
        return marco
