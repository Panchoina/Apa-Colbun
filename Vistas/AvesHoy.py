# =====================================================================
# Vistas/AvesHoy.py — pantalla "Aves de hoy".
#
# Contiene: una tarjeta por especie avistada hoy (foto, última hora, cuántas veces)
# y una fila de datos curiosos del día. Se actualiza sola si llega un avistamiento.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import datetime
import tkinter as tk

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

        # ---------- Sin avistamientos: mensaje centrado + botón a la cámara ----------
        if not resumen:
            self._desplazable = None
            centro = tk.Frame(self.contenido, bg=p["BG"])
            centro.pack(expand=True)
            tk.Label(centro, text="🔭", bg=p["BG"], font=self.f(54)).pack()
            tk.Label(centro, text=self.t("empty_title"), bg=p["BG"], fg=p["TEXT"],
                     font=self.f(18, titulo=True)).pack(pady=(8, 4))
            tk.Label(centro, text=self.t("empty_text"), bg=p["BG"], fg=p["MUTED"],
                     font=self.f(12)).pack(pady=(0, 18))
            self.boton(centro, self.t("open_live"), lambda: self.ir("envivo"), "cta", tam=12).pack()
            self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)
            return

        # ---------- Con avistamientos: banda de título + grilla de tarjetas ----------
        subtitulo = f"{fecha}  ·  {self.t('today_sub')}"
        extra, _ = self._pagina_con_grilla(
            resumen, self.tarjeta_avistamiento, self.t("today_title"), subtitulo)

        # ---------- Datos curiosos del día (fila de "chips") ----------
        chips = [f"🐦  {len(filas)} {self.t('sightings')}",
                 f"🦆  {len(resumen)} {self.t('different_species')}"]
        pico = Historial.hora_pico(filas)                  # hora con más avistamientos
        if pico is not None:
            chips.append(f"⏰  {self.t('busiest')}: {self.hora_redonda(pico)}")
        mas = max(resumen, key=lambda r: r["veces"])        # especie más vista
        if len(resumen) > 1 or mas["veces"] > 1:
            chips.append(f"⭐  {self.t('most_seen')}: {mas['ave']['nombre']}")
        fila = tk.Frame(extra, bg=p["BG"])
        fila.pack(fill="x", pady=(14, 0))
        for texto in chips:
            tk.Label(fila, text=texto, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(10, True),
                     padx=14, pady=8, highlightthickness=1,
                     highlightbackground=p["BORDER"]).pack(side="left", padx=(0, 10), pady=2)
        self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)

    def _refrescar_historial(self):
        """Si llegó un avistamiento nuevo mientras el visitante mira, se actualiza solo."""
        if self.vista != "historial":
            return
        if len(Historial.obtener_avistamientos_hoy(forzar=True)) != self._n_historial:
            self.construir()
        else:
            self._job_vista = self.app.after(REFRESCO_MS, self._refrescar_historial)
