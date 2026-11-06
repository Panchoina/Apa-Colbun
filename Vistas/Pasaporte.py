# =====================================================================
# Vistas/Pasaporte.py — pasaporte de aves (juego para el visitante).
#
# Cada visitante colecciona "sellos": al acertar al menos SELLO_MIN_ACIERTOS
# preguntas de la trivia de un ave, gana el sello de esa ave. En el inicio se ve
# su avance (anillo + barra que se llena con animación) y cada tarjeta con sello
# muestra una medalla. Con 5/5 cae confeti.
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
from Config import INACTIVIDAD_REINICIO_S, SELLO_MIN_ACIERTOS
from Componentes import Efectos
from Negocio.Aves import AVES, ESTADO_ACTIVA

ALTO_FRANJA = 84            # alto de la franja del pasaporte en el inicio (px)
MARGEN = 8                  # espacio para la sombra de la franja (px)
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
        self.app.after(REVISION_INACTIVIDAD_MS, self._vigilar_inactividad)

    # =================================================================
    # Franja del pasaporte (pantalla de inicio)
    # =================================================================
    def franja_pasaporte(self, parent):
        """Tarjeta con un anillo de progreso, título, ayuda, barra y botón "Nuevo visitante".
        La barra y el anillo se llenan con una animación desde el valor que se vio la
        última vez (así, al volver de una trivia ganada, se ve cómo avanza)."""
        p = self.p
        n, total = self.progreso_pasaporte()
        c = tk.Canvas(parent, height=ALTO_FRANJA + 2 * MARGEN, bg=p["BG"], highlightthickness=0, bd=0)
        c.pack(fill="x", pady=(10, 0))
        boton = self.boton(c, self.t("new_visitor"), self.reiniciar_pasaporte, "suave", tam=9,
                           padx=12, pady=6)
        ventana_boton = c.create_window(0, 0, window=boton, anchor="e", state="hidden")
        desde = min(self._sellos_mostrados, total) / total
        estado = {"frac": desde}
        completo = n >= total

        def dibujar(frac):
            ancho = c.winfo_width()
            if ancho < 300:
                return
            c.delete("dib")
            figuras = c._figuras = []               # imágenes de este cuadro (que no se borren)

            def figura(pil, x, y, ancla="center"):
                foto = ImageTk.PhotoImage(pil)
                figuras.append(foto)
                return c.create_image(x, y, anchor=ancla, image=foto, tags="dib")

            w = ancho - 2 * MARGEN
            # Fondo: tarjeta redondeada con sombra (en caché por tamaño)
            clave = ("pasaporte", w, p["SURFACE"], p["BORDER"], p["BG"])
            if clave not in self._imgs:
                self._imgs[clave] = ImageTk.PhotoImage(Efectos.fondo_tarjeta(
                    w, ALTO_FRANJA, 16, p["SURFACE"], p["BORDER"], p["BG"], MARGEN))
            c.create_image(0, 0, anchor="nw", image=self._imgs[clave], tags="dib")
            # Anillo de progreso (aro gris + arco verde que crece), con bordes suaves
            cx, cy, r = MARGEN + 46, MARGEN + ALTO_FRANJA / 2, 27
            figura(Efectos.anillo(2 * r + 8, 8, p["PLACEHOLDER"], p["OK"], round(frac, 3)), cx, cy)
            c.create_text(cx, cy, text=f"{round(frac * total)}/{total}", font=self.f(12, True),
                          fill=p["TEXT"], tags="dib")
            # Título, ayuda y barra
            x = cx + r + 22
            c.create_text(x, MARGEN + 16, anchor="nw", text=self.t("passport_title"),
                          font=self.f(13, True), fill=p["TEXT"], tags="dib")
            ayuda = self.t("passport_done") if completo else self.t("passport_hint").format(
                n=SELLO_MIN_ACIERTOS)
            c.create_text(x, MARGEN + 40, anchor="nw", text=ayuda, font=self.f(10), fill=p["MUTED"],
                          tags="dib", width=max(150, w - x - 190))
            largo = max(60, w - x - 190)
            yb = MARGEN + ALTO_FRANJA - 18
            figura(Efectos.barra(int(largo), 10, p["PLACEHOLDER"]), x, yb, "w")
            if frac > 0:
                figura(Efectos.barra(max(10, int(largo * frac)), 10, p["OK"]), x, yb, "w")
            # Botón "Nuevo visitante" a la derecha (solo si hay sellos que borrar)
            c.coords(ventana_boton, MARGEN + w - 18, cy)
            c.itemconfig(ventana_boton, state="normal" if self.sellos else "hidden")
            c.tag_raise(ventana_boton)

        c.bind("<Configure>", lambda e: dibujar(estado["frac"]))
        hasta = n / total

        def paso(t):
            estado["frac"] = desde + (hasta - desde) * t
            dibujar(estado["frac"])

        if hasta != desde:                          # solo se anima si el avance cambió
            Efectos.animar(c, 24, 25, paso, retraso=350)
        self._sellos_mostrados = n
        return c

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
