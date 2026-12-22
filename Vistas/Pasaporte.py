# =====================================================================
# Vistas/Pasaporte.py — pasaporte de aves (juego para el visitante).
#
# Cada visitante colecciona "sellos": al acertar al menos SELLO_MIN_ACIERTOS
# preguntas de la trivia de un ave, gana el sello de esa ave. En el inicio se ve
# su avance en una tarjeta flotante sobre la portada (anillo + barra que se llena
# con animación) y cada tarjeta con sello muestra su medalla naranja. Con 5/5 cae confeti.
#
# El pasaporte vive solo en memoria (no se guarda en la base de datos): como la app
# es un kiosco compartido, se borra con el botón "Nuevo visitante" o solo, después
# de INACTIVIDAD_REINICIO_S segundos sin que nadie toque la pantalla.
#
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import time
import tkinter as tk

from PIL import ImageTk

import Estilo
from Config import INACTIVIDAD_PANEL_S, INACTIVIDAD_REINICIO_S, MODO_KIOSCO
from Componentes import Efectos
from Negocio.Aves import AVES, ESTADO_ACTIVA

REVISION_INACTIVIDAD_MS = 15000


class Pasaporte:
    """Sellos del visitante actual y sus animaciones."""

    # =================================================================
    # Estado del pasaporte
    # =================================================================
    def _ids_activos(self):
        return {a["id"] for a in AVES if a["estado"] == ESTADO_ACTIVA}

    def progreso_pasaporte(self):
        """(sellos ganados, total de aves activas)."""
        activos = self._ids_activos()
        return len(self.sellos & activos), max(1, len(activos))

    def ganar_sello(self, id_ave):
        """Agrega el sello del ave. Devuelve True si es nuevo."""
        if id_ave in self.sellos:
            return False
        self.sellos.add(id_ave)
        return True

    def reiniciar_pasaporte(self):
        """Borra los sellos (nuevo visitante) y vuelve al inicio."""
        self.sellos.clear()
        self.trivia = None
        self.narrador.callar()
        self.ir("inicio")

    # =================================================================
    # Reinicio automático por inactividad (kiosco compartido)
    # =================================================================
    def registrar_actividad(self, _=None):
        self._ultima_actividad = time.monotonic()

    def _vigilar_inactividad(self):
        inactivo = time.monotonic() - self._ultima_actividad
        hay_algo = self.sellos or self.vista != "inicio"
        # Nunca se reinicia mientras el personal está en el panel de administrador
        if inactivo > INACTIVIDAD_REINICIO_S and hay_algo and not self.vista.startswith("admin"):
            print("[INFO] Sin actividad: se reinicia para el próximo visitante")
            self.registrar_actividad()
            self.reiniciar_pasaporte()
        # En modo kiosco la cámara que abrió un visitante no queda abierta para el siguiente
        if (MODO_KIOSCO and inactivo > INACTIVIDAD_REINICIO_S and self.camara_abierta()
                and not (self.pantalla_camara and self.ajustes_pantallas["camara_siempre"])):
            self.cerrar_camara()
        # En modo kiosco el panel (o su pantalla de acceso) no queda abierto si el personal se va:
        # desde ahí se puede cerrar la app
        if MODO_KIOSCO and self.vista.startswith("admin"):
            if inactivo > (INACTIVIDAD_PANEL_S if self.admin else INACTIVIDAD_REINICIO_S):
                print("[INFO] Sin actividad: se cierra el panel del personal")
                self._form_cambiado = None              # sin preguntar: no hay nadie que responda
                self.ir("inicio")
        self.app.after(REVISION_INACTIVIDAD_MS, self._vigilar_inactividad)

    # =================================================================
    # Franja del pasaporte (pantalla de inicio)
    # =================================================================
    def pasaporte_en_portada(self, c, x0, y0, w, h):
        """Tarjeta flotante del pasaporte sobre la portada del inicio (diseño Canva):
        título, anillo grande con "3/8 sellos", "Completa tu recorrido" y una barra.
        El anillo y la barra se llenan con una animación desde el valor que se vio la
        última vez (al volver de una trivia ganada se ve cómo avanza)."""
        p = self.p
        n, total = self.progreso_pasaporte()
        m = 14                                          # margen de la sombra de la tarjeta
        fondo = ImageTk.PhotoImage(Efectos.tarjeta_flotante(w, h, 22, p["PANEL"], m))
        figuras = {"fondo": fondo}
        c._pasaporte = figuras                          # que Python no las borre de memoria
        c.create_image(x0 - m, y0 - m, anchor="nw", image=fondo)
        cx = x0 + w / 2
        c.create_text(cx, y0 + 30, text=self.t("passport_card"), font=self.f(14, True), fill=p["TITULO"],
                      width=w - 40, justify="center")
        completo = n >= total
        nota = self.t("passport_done") if completo else self.t("passport_go")
        c.create_text(cx, y0 + h - 64, text=nota, font=self.f(9, True), fill=p["MUTED"], width=w - 30,
                      justify="center")
        if self.sellos:                                 # borrar sellos para la próxima persona
            c.create_text(cx, y0 + h - 16, text=self.t("new_visitor"), font=self.f(9, True),
                              fill=p["ACCENT"], tags="nuevo")
            c.tag_bind("nuevo", "<Button-1>", lambda e: self.reiniciar_pasaporte())
            c.tag_bind("nuevo", "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind("nuevo", "<Leave>", lambda e: c.configure(cursor=""))

        desde = min(self._sellos_mostrados, total) / total
        hasta = n / total
        diam, ancho_barra, yb = 116, w - 56, y0 + h - 40

        def dibujar(frac):
            c.delete("pas")
            anillo = ImageTk.PhotoImage(Efectos.anillo(diam, 12, p["PLACEHOLDER"], p["OK"], round(frac, 3)))
            pista = ImageTk.PhotoImage(Efectos.barra(ancho_barra, 12, p["PLACEHOLDER"]))
            figuras.update(anillo=anillo, pista=pista)
            yc = y0 + 64 + diam / 2
            c.create_image(cx, yc, image=anillo, tags="pas")
            c.create_text(cx, yc - 8, text=f"{round(frac * total)}/{total}", font=self.f(24, True),
                          fill=p["TITULO"], tags="pas")
            c.create_text(cx, yc + 20, text=self.t("passport_sub"), font=self.f(9, True), fill=p["MUTED"],
                          tags="pas")
            c.create_image(x0 + 28, yb, anchor="w", image=pista, tags="pas")
            if frac > 0:
                lleno = ImageTk.PhotoImage(Efectos.barra(max(12, int(ancho_barra * frac)), 12, p["OK"]))
                figuras["lleno"] = lleno
                c.create_image(x0 + 28, yb, anchor="w", image=lleno, tags="pas")

        dibujar(desde)

        def paso(t):
            dibujar(desde + (hasta - desde) * t)

        if hasta != desde:                              # solo se anima si el avance cambió
            Efectos.animar(c, 24, 25, paso, retraso=350)
        self._sellos_mostrados = n

    # =================================================================
    # Sello ganado (pantalla de resultado de la trivia)
    # =================================================================
    def mostrar_sello(self, parent, ave, nuevo, perfecto):
        """Sello circular que "cae" sobre la tarjeta (se achica de grande a normal con un
        pequeño rebote). Con 5/5 además cae confeti sobre la ventana."""
        p = self.p
        lado = 170
        c = tk.Canvas(parent, width=lado, height=lado, bg=p["SURFACE"], highlightthickness=0, bd=0)
        c.pack(pady=(0, 6))
        nombre = ave["nombre"].upper()
        if len(nombre) > 16:                        # nombres largos: solo la primera palabra
            nombre = nombre.split()[0]

        def dibujar(escala, color):
            c.delete("all")
            cx = cy = lado / 2
            # Aros del sello como imagen suavizada (doble aro: grueso + punteado)
            diam = max(10, int(124 * escala))
            aros = ImageTk.PhotoImage(Efectos.sello(diam, color, round(5 * escala), round(2 * escala)))
            c._aros = aros                          # que Python no la borre de memoria
            c.create_image(cx, cy, image=aros)
            c.create_text(cx, cy - 26 * escala, text="★", fill=color,
                          font=(self.fuentes["texto"], max(8, int(20 * escala)), "bold"))
            c.create_text(cx, cy + 6 * escala, text=self.t("stamp_title"), fill=color,
                          font=self.f(max(7, int(13 * escala)), True))
            c.create_text(cx, cy + 26 * escala, text=nombre, fill=color,
                          font=self.f(max(7, int(9 * escala)), True))

        if not nuevo:                               # ya lo tenía: se muestra quieto
            dibujar(1.0, p["CTA"])
            return c

        # El sello baja desde 2.2 veces su tamaño, se pasa un poco (0.92) y vuelve a 1
        def caer(t):
            escala = 2.2 - 1.28 * t if t < 1 else 1.0
            if t > 0.85:
                escala = 0.92 + (t - 0.85) / 0.15 * 0.08
            mezcla = Estilo.mezclar(p["SURFACE"], p["CTA"], min(1, t * 1.4))
            dibujar(escala, mezcla)

        Efectos.animar(c, 16, 22, caer, retraso=250)
        if perfecto:
            colores = [p["C1"], p["C2"], p["C3"], Estilo.AMARILLO, Estilo.AZUL_OSCURO]
            self.app.after(500, lambda: Efectos.Confeti(self.app, colores))
        return c
