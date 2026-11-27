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


class VistaAvesHoy:
    """Resumen de los avistamientos del día."""

    def vista_historial(self):
        p = self.p
        # Avistamientos de hoy (base de datos + fotos de la carpeta Capturas)
        filas = Historial.obtener_avistamientos_hoy(forzar=True)
        self._n_historial = len(filas)

        # Un elemento por especie, con su ave del catálogo
        resumen = []
        for r in Historial.resumir_por_ave(filas):
            ave = self.ave_por_id(r["id_ave"])
            if ave:
                resumen.append(dict(r, ave=ave))

        # Fecha de hoy escrita según el idioma ("Jueves 6 de noviembre" / "Thursday, November 6")
        hoy = datetime.date.today()
        dia, mes = self.t("dias")[hoy.weekday()], self.t("meses")[hoy.month - 1]
        fecha = f"{dia}, {mes} {hoy.day}" if self.lang == "en" else f"{dia.capitalize()} {hoy.day} de {mes}"

        # ---------- Sin avistamientos: mensaje centrado ----------
        if not resumen:
            self._desplazable = None
            centro = tk.Frame(self.contenido, bg=p["BG"])
            centro.pack(expand=True)
            tk.Label(centro, text="🔭", bg=p["BG"], font=self.f(54)).pack()
            tk.Label(centro, text=self.t("empty_title"), bg=p["BG"], fg=p["TEXT"],
                     font=self.f(18, titulo=True)).pack(pady=(8, 4))
            tk.Label(centro, text=self.t("empty_text"), bg=p["BG"], fg=p["MUTED"],
                     font=self.f(12)).pack(pady=(0, 18))
            self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)
            return

        # ---------- Con avistamientos (diseño Figma): banda blanca + chips + tarjetas ----------
        subtitulo = f"{fecha}  ·  {self.t('today_sub')}"
        extra, _ = self._pagina_con_grilla(
            resumen, self.tarjeta_avistamiento, None, None, minimo=230,
            portada=lambda parent, ancho: self._banda_hoy(parent, ancho, subtitulo))

        # ---------- Datos curiosos del día: chips con un círculo de color ----------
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
        if self.vista != "historial":
            return
        if len(Historial.obtener_avistamientos_hoy(forzar=True)) != self._n_historial:
            self.construir()
        else:
            self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)

    def _banda_hoy(self, parent, ancho, subtitulo):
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
        tk.Label(textos, text=self.t("today_title"), bg=p["SURFACE"], fg=p["TITULO"],
                 font=self.f(24, titulo=True)).pack(anchor="w")
        tk.Label(textos, text=subtitulo, bg=p["SURFACE"], fg=p["ACCENT"], font=self.f(11, True)).pack(anchor="w")
        return marco
