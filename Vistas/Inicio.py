# =====================================================================
# Vistas/Inicio.py — pantalla de inicio.
#
# Contiene: la banda de título y la grilla con las aves activas.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
from Negocio import Historial
from Negocio.Aves import AVES, ESTADO_ACTIVA


class VistaInicio:
    """Pantalla de inicio: una tarjeta por cada ave activa."""

    def vista_inicio(self):
        # Solo se muestran las aves que el personal dejó como "activas"
        activas = [a for a in AVES if a["estado"] == ESTADO_ACTIVA]

        # Ids de las especies vistas hoy: llevan la etiqueta "Vista hoy" en su tarjeta
        hoy = {r["id_ave"] for r in Historial.resumir_por_ave(Historial.obtener_avistamientos_hoy())}
        n_hoy = len(hoy)

        # Si hubo avistamientos, la banda de título muestra un botón hacia "Aves de hoy"
        boton = (f"🐦  {n_hoy} {self.t('species_today')}  →", lambda: self.ir("historial")) if n_hoy else None

        def crear(parent, ave, w, h):
            # La grilla llama a esta función para dibujar cada tarjeta con el tamaño que le toca
            return self.tarjeta_ave(parent, ave, w, h, lambda a=ave: self.ir("ave", a),
                                    badge=self.t("seen_today") if ave["id"] in hoy else None)

        self._pagina_con_grilla(activas, crear, self.t("hero_title"), self.t("hero_sub"), boton)
