# =====================================================================
# Vistas/Inicio.py — pantalla de inicio (diseño Canva).
#
# Contiene: la portada a todo el ancho (foto en movimiento con borde de ola, título
# grande, botón naranja y la tarjeta flotante del pasaporte) y la grilla de aves.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import tkinter as tk

from PIL import ImageTk

from Config import RUTA_PORTADA
from Componentes import Efectos
from Negocio import Historial
from Negocio.Aves import AVES, ESTADO_ACTIVA

ALTO_PORTADA = 340          # alto de la portada del inicio (px)
ANCHO_PASAPORTE = 250       # tarjeta flotante del pasaporte
ALTO_PASAPORTE = 268


class VistaInicio:
    """Pantalla de inicio: portada con el pasaporte y una tarjeta por cada ave activa."""

    def vista_inicio(self):
        # Solo se muestran las aves que el personal dejó como "activas"
        activas = [a for a in AVES if a["estado"] == ESTADO_ACTIVA]

        # Ids de las especies vistas hoy: llevan la píldora "Vista hoy" en su tarjeta
        hoy = {r["id_ave"] for r in Historial.resumir_por_ave(Historial.obtener_avistamientos_hoy())}
        n_hoy = len(hoy)

        # Si hubo avistamientos, la portada muestra un botón hacia "Aves de hoy"
        boton = (f"{n_hoy} {self.t('species_today')}  →", lambda: self.ir("historial")) if n_hoy else None

        def crear(parent, ave, w, h):
            # La grilla llama a esta función para dibujar cada tarjeta con el tamaño que le toca.
            # La medalla del pie se pinta naranja si el visitante ya ganó el sello de esa ave.
            return self.tarjeta_ave(parent, ave, w, h, lambda a=ave: self.ir("ave", a),
                                    badge=self.t("seen_today") if ave["id"] in hoy else None,
                                    sello=ave["id"] in self.sellos)

        # Foto de portada: el paisaje del humedal (Config.RUTA_PORTADA). Si no está, la de
        # un ave vista hoy (o una que va cambiando cada vez que se vuelve al inicio).
        if self.resolver_imagen(RUTA_PORTADA):
            foto = RUTA_PORTADA
        else:
            candidatas = [a for a in activas if a["id"] in hoy] or activas
            self._portada = (getattr(self, "_portada", -1) + 1) % max(1, len(candidatas))
            foto = candidatas[self._portada]["imagen"] if candidatas else None
        self._pagina_con_grilla(
            activas, crear, None, None, minimo=170, max_cols=6,
            portada=lambda parent, ancho: self._portada_inicio(parent, ancho, foto, boton))

    def _portada_inicio(self, parent, ancho, foto, boton):
        """Portada a todo el ancho: foto que se desliza lento, título, botón y pasaporte."""
        p = self.p
        alto = ALTO_PORTADA
        c = tk.Canvas(parent, width=ancho, height=alto, bg=p["BG"], highlightthickness=0, bd=0)
        real = self.resolver_imagen(foto) if foto else None
        if real:
            self._fondo_hero_foto(c, real, ancho, alto, ola=True)
        else:
            c.create_rectangle(0, 0, ancho, alto, fill=p["HERO_B"], outline="")

        # ---------- Título y subtítulo (con sombra para que se lean sobre cualquier foto) ----------
        x, ancho_txt = 48, max(320, ancho - ANCHO_PASAPORTE - 150)
        y = 40
        for texto, fuente, color in ((self.t("hero_title_2"), self.f(30, titulo=True), "#FFFFFF"),
                                     (self.t("hero_sub"), self.f(12), "#DDF3FA")):
            c.create_text(x + 2, y + 2, anchor="nw", text=texto, font=fuente, fill="#06161E", width=ancho_txt)
            t = c.create_text(x, y, anchor="nw", text=texto, font=fuente, fill=color, width=ancho_txt)
            y = c.bbox(t)[3] + 12

        # ---------- Botón naranja grande con degradado ----------
        if boton:
            texto, comando = boton
            fuente = self.f(15, True)
            medida = self._fuente(fuente)
            bw, bh = medida.measure(texto) + 64, medida.metrics("linespace") + 26
            fotos = [ImageTk.PhotoImage(Efectos.pildora_degradado(bw, bh, a, b))
                     for a, b in (("#FF9A3D", "#FF6A1A"), ("#FFAE5C", "#FF7D33"))]
            c._boton = fotos                        # que Python no las borre de memoria
            fig = c.create_image(x, y + 6, anchor="nw", image=fotos[0], tags="btn")
            c.create_text(x + bw / 2, y + 6 + bh / 2, text=texto, font=fuente, fill="#FFFFFF", tags="btn")
            c.tag_bind("btn", "<Enter>", lambda e: (c.itemconfig(fig, image=fotos[1]), c.configure(cursor="hand2"),
                                                    self._programar_voz(self._limpiar_voz(texto))))
            c.tag_bind("btn", "<Leave>", lambda e: (c.itemconfig(fig, image=fotos[0]), c.configure(cursor="")))
            c.tag_bind("btn", "<Button-1>", lambda e: comando())

        # ---------- Pasaporte flotante a la derecha (ver Vistas/Pasaporte.py) ----------
        self.pasaporte_en_portada(c, ancho - ANCHO_PASAPORTE - 40, 26, ANCHO_PASAPORTE, ALTO_PASAPORTE)
        return c
