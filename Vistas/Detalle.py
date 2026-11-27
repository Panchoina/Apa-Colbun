# =====================================================================
# Vistas/Detalle.py — ficha de un ave (diseño Canva).
#
# Contiene: a la izquierda la foto grande con el nombre encima (y "Volver");
# a la derecha tarjetas con hábitat, alimentación, "¿Sabías que…?", descripción,
# fotos de hoy (miniaturas que se pueden tocar), el canto del ave y el botón de
# la trivia.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import time
import tkinter as tk

from PIL import Image, ImageOps, ImageTk

import Estilo
import Idiomas
from Config import INTERVALO_CARRUSEL_MIN, obtener_ruta_sonido
from Componentes import Efectos
from Componentes.Reproductor import Reproductor
from Negocio import Conservacion, Historial

SEPARACION = 18             # espacio entre la foto y el panel derecho (px)
ALTO_DATO = 62              # alto de cada tarjeta de hábitat / alimentación
MINIATURAS = 4              # fotos visibles a la vez en "Fotos de hoy"


class VistaDetalle:
    """Ficha de un ave: foto grande a la izquierda y su información a la derecha."""

    def vista_ave(self):
        p, ave = self.p, self.ave_actual
        cont = self._scroll()                       # toda la ficha se puede desplazar
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=20, pady=16)
        pagina.pack(fill="both", expand=True)

        # Anchos: la foto ocupa ~44 % y el panel el resto
        total = max(900, self.app.winfo_width() - 14 - 40 - 10)
        ancho_foto = int(total * 0.44)
        ancho_der = total - ancho_foto - SEPARACION
        alto_foto = 580

        # Fotos disponibles: la de referencia + una de hoy por intervalo (ver Config.py)
        fotos_hoy = Historial.fotos_del_dia(ave["id"], minutos=INTERVALO_CARRUSEL_MIN)
        items = []
        if self.resolver_imagen(ave["imagen"]):
            items.append({"ruta": ave["imagen"], "leyenda": self.t("photo_ref")})
        for fila in fotos_hoy:
            items.append({"ruta": fila["urlimagen"],
                          "leyenda": f"{self.t('spotted_at')} {self.hora(fila['momento'])}"})

        # ---------- Izquierda: foto grande ----------
        foto = self._foto_grande(pagina, ave, ancho_foto, alto_foto, items[0]["ruta"] if items else None)
        foto.grid(row=0, column=0, sticky="n")

        # ---------- Derecha: panel con la información ----------
        der = tk.Frame(pagina, bg=p["BG"])
        der.grid(row=0, column=1, sticky="nw", padx=(SEPARACION, 0))
        mitad = (ancho_der - 2 * 16 - 8) // 2      # dos tarjetas + sus márgenes de sombra + separación

        # Fila 1: hábitat + alimentación (izquierda) y "¿Sabías que…?" (derecha)
        fila1 = tk.Frame(der, bg=p["BG"])
        fila1.pack(fill="x")
        datos = tk.Frame(fila1, bg=p["BG"])
        datos.pack(side="left", anchor="n")
        for icono, clave, valor in (("≋", "habitat", ave["habitat"]), ("❦", "diet", ave["dieta"])):
            if valor:
                self._tarjeta_dato(datos, mitad, icono, self.t(clave), valor, p["C2"]).pack()
        if ave["dato"]:
            self._tarjeta_sabias(fila1, mitad, 2 * ALTO_DATO + 16, ave["dato"]).pack(side="right", anchor="n")

        # Estado de conservación, con el color de la Lista Roja de la UICN
        # (si el ave aún no tiene el dato, no se muestra nada)
        cons = ave.get("conservacion", Conservacion.SIN_DATO)
        if cons != Conservacion.SIN_DATO:
            fondo, letra = Conservacion.colores(cons)
            self.pildora(der, f"🛡  {self.t('conservation')}: {Conservacion.nombre(cons, self.lang)} ({cons})",
                         lambda: None, fondo, letra, p["BG"], tam=10, padx=14, pady=6).pack(anchor="w", pady=(10, 0))

        # Fila 2: descripción y botones de lectura en voz alta
        tk.Label(der, text=ave["descripcion"], bg=p["BG"], fg=p["TEXT"], font=self.f(11),
                 wraplength=ancho_der - 10, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(6, 8))
        self._botones_lectura(der, ave)

        # Fila 3: fotos de hoy (miniaturas; al tocar una se muestra en grande)
        self._fotos_de_hoy(der, ancho_der, items, foto).pack(anchor="w", pady=(10, 6))

        # Fila 4: canto del ave (reproductor compacto en una fila)
        sonido = tk.Frame(der, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"],
                          padx=12, pady=8)
        sonido.pack(fill="x", pady=(0, 14))
        Reproductor(
            parent=sonido,
            ruta_audio=obtener_ruta_sonido(ave.get("audio", "")),
            fuente=self.f,
            on_play=lambda: self.subtitular(ave),
            # Textos "rp_*" del idioma actual sin el prefijo (rp_play -> play)
            textos={k[3:]: v for k, v in Idiomas.TEXTOS[self.lang].items() if k.startswith("rp_")},
            paleta=p,
            compacto=True,
        ).construir()

        # Fila 5: botón naranja grande de la trivia (a todo el ancho del panel)
        if ave["trivia"]:
            self._boton_trivia(der, ancho_der, ave).pack(anchor="w")

    # =================================================================
    # Piezas de la ficha
    # =================================================================
    def _foto_grande(self, parent, ave, ancho, alto, ruta):
        """Foto del ave con esquinas redondeadas, degradado oscuro abajo y, encima, el
        nombre, el nombre científico, "Volver" y la medalla del pasaporte."""
        p = self.p
        c = tk.Canvas(parent, width=ancho, height=alto, bg=p["BG"], highlightthickness=0, bd=0)
        img = c.create_image(0, 0, anchor="nw")

        def mostrar(ruta_nueva):
            real = self.resolver_imagen(ruta_nueva)
            clave = ("ficha", real, ancho, alto, p["BG"])
            if clave not in self._imgs:
                if real:
                    im = ImageOps.fit(self._original(real), (ancho, alto), Image.LANCZOS, centering=(0.5, 0.45))
                    im = Efectos.oscurecer_para_texto(im, 0.85, desde="abajo")
                else:                               # sin foto: el degradado de la marca
                    im = Estilo.degradado(ancho, alto, p["HERO_A"], p["HERO_B"])
                self._imgs[clave] = ImageTk.PhotoImage(Efectos.redondear(im, 24, p["BG"]))
            c.itemconfig(img, image=self._imgs[clave])

        c.mostrar = mostrar                          # las miniaturas lo usan para cambiar la foto
        mostrar(ruta)

        # "← Todas las aves": píldora blanca dibujada sobre la foto (con bordes transparentes)
        texto = self.t("back_birds")
        fuente = self.f(10, True)
        medida = self._fuente(fuente)
        bw, bh = medida.measure(texto) + 28, medida.metrics("linespace") + 14
        pildoras = [ImageTk.PhotoImage(Efectos.pildora(bw, bh, col)) for col in (p["SURFACE"], p["HOVER"])]
        c._volver = pildoras
        fig = c.create_image(18, 18, anchor="nw", image=pildoras[0], tags="volver")
        c.create_text(18 + bw / 2, 18 + bh / 2, text=texto, font=fuente, fill=p["TITULO"], tags="volver")
        c.tag_bind("volver", "<Enter>", lambda e: (c.itemconfig(fig, image=pildoras[1]), c.configure(cursor="hand2"),
                                                   self._programar_voz(self._limpiar_voz(texto))))
        c.tag_bind("volver", "<Leave>", lambda e: (c.itemconfig(fig, image=pildoras[0]), c.configure(cursor="")))
        c.tag_bind("volver", "<Button-1>", lambda e: self.ir("inicio"))
        if ave["id"] in self.sellos:                 # medalla del pasaporte
            self.medalla(c, ancho - 46, 46, 26)

        # Nombre (grande) y nombre científico, con sombra; entran subiendo suavemente
        subtitulo = ave["cientifico"]
        if ave["nombre_local"] and ave["nombre_local"].lower() != ave["nombre"].lower():
            subtitulo += f"  ·  {self.t('local_name')} {ave['nombre_local']}"
        # Anclados abajo ("sw"): si el nombre ocupa dos líneas, crece hacia arriba y no
        # se monta sobre el nombre científico
        for x, y, texto, fuente, color in ((28, alto - 66, ave["nombre"], self.f(30, titulo=True), "#FFFFFF"),
                                           (30, alto - 28, subtitulo, self.f(12, italic=True), "#DDF3FA")):
            c.create_text(x + 2, y + 2, anchor="sw", text=texto, font=fuente, fill="#06161E",
                          width=ancho - 56, tags="texto")
            c.create_text(x, y, anchor="sw", text=texto, font=fuente, fill=color, width=ancho - 56, tags="texto")
        c.move("texto", 0, 16)
        movido = {"y": 16}

        def subir(t):
            nuevo = round(16 * (1 - t))
            c.move("texto", 0, nuevo - movido["y"])
            movido["y"] = nuevo

        Efectos.animar(c, 10, 18, subir, retraso=80)
        return c

    def _tarjeta_dato(self, parent, ancho, icono, titulo, valor, color):
        """Tarjeta pequeña: círculo de color con un ícono, título y valor (hábitat, dieta)."""
        p = self.p
        alto = ALTO_DATO
        c = tk.Canvas(parent, width=ancho + 16, height=alto + 16, bg=p["BG"], highlightthickness=0, bd=0)
        fondo = ImageTk.PhotoImage(Efectos.fondo_tarjeta(ancho, alto, 18, p["HOVER"], p["HOVER"], p["BG"], 8))
        circulo = ImageTk.PhotoImage(Efectos.circulo(40, color))
        c._fotos = (fondo, circulo)
        c.create_image(0, 0, anchor="nw", image=fondo)
        c.create_image(8 + 32, 8 + alto / 2, image=circulo)
        c.create_text(8 + 32, 8 + alto / 2, text=icono, fill="#FFFFFF", font=(self.fuentes["texto"], 16, "bold"))
        c.create_text(8 + 62, 8 + 12, anchor="nw", text=titulo, font=self.f(11, True), fill=p["TITULO"])
        lineas = self._lineas(valor, self._fuente(self.f(9)), ancho - 74, 2)
        c.create_text(8 + 62, 8 + 32, anchor="nw", text="\n".join(lineas), font=self.f(9), fill=p["TEXT"])
        return c

    def _tarjeta_sabias(self, parent, ancho, alto, dato):
        """Tarjeta amarilla "¿Sabías que…?" con un foco, como en el diseño Canva."""
        p = self.p
        c = tk.Canvas(parent, width=ancho + 16, height=alto + 16, bg=p["BG"], highlightthickness=0, bd=0)
        fondo = ImageTk.PhotoImage(Efectos.fondo_tarjeta(ancho, alto, 18, p["TIP_BG"], p["TIP_BORDE"], p["BG"], 8))
        foco = ImageTk.PhotoImage(Efectos.circulo(34, p["TIP_BORDE"]))
        c._fotos = (fondo, foco)
        c.create_image(0, 0, anchor="nw", image=fondo)
        c.create_image(8 + 30, 8 + 28, image=foco)
        c.create_text(8 + 30, 8 + 28, text="💡", font=self.f(12))
        c.create_text(8 + 56, 8 + 18, anchor="nw", text=self.t("did_you_know").replace("💡", "").strip(),
                      font=self.f(11, True), fill=p["TITULO"])
        fuente = self.f(10)
        lineas = self._lineas(dato, self._fuente(fuente), ancho - 32, 5)
        c.create_text(8 + 16, 8 + 50, anchor="nw", text="\n".join(lineas), font=fuente, fill=p["TEXT"])
        return c

    def _botones_lectura(self, parent, ave):
        """Píldoras "Léemelo en voz alta" y "Pausar / Continuar" (accesibilidad)."""
        p = self.p
        fila = tk.Frame(parent, bg=p["BG"])
        fila.pack(anchor="w")
        lectura = {"pausada": False}

        def leer():
            texto = f"{ave['nombre']}. {ave['descripcion']} {self.t('voz_dato')} {ave['dato']}"
            lectura["pausada"] = False
            # Mientras se lee, el narrador del mouse no interrumpe (≈13 letras por segundo).
            self._silencio_hasta = time.monotonic() + len(texto) / 13 + 1
            self.hablar(texto, forzar=True)

        def pausar():
            lectura["pausada"] = not lectura["pausada"]
            if lectura["pausada"]:
                self._silencio_hasta = 0.0
                self.narrador.pausar()
            else:
                self.narrador.reanudar()

        self.pildora(fila, self.t("read_aloud"), leer, p["HOVER"], p["TITULO"], p["BG"], tam=10,
                     padx=14, pady=7).pack(side="left")
        pausa = self.pildora(fila, self.t("pause_read"), pausar, p["HOVER"], p["TITULO"], p["BG"], tam=10,
                             padx=14, pady=7)
        pausa._mudo = True                           # no se narra, para no cortar la lectura
        pausa.pack(side="left", padx=(8, 0))

    def _fotos_de_hoy(self, parent, ancho, items, foto_grande):
        """Tarjeta "Fotos de hoy": miniaturas redondeadas con flechas para avanzar.
        Tocar una miniatura la muestra en la foto grande de la izquierda."""
        p = self.p
        alto, m = 150, 8
        ancho -= 2 * m
        c = tk.Canvas(parent, width=ancho + 2 * m, height=alto + 2 * m, bg=p["BG"], highlightthickness=0, bd=0)
        fondo = ImageTk.PhotoImage(Efectos.fondo_tarjeta(ancho, alto, 18, p["SURFACE"], p["BORDER"], p["BG"], m))
        flecha = ImageTk.PhotoImage(Efectos.circulo(34, p["ACCENT"]))
        c._fotos = [fondo, flecha]
        c.create_image(0, 0, anchor="nw", image=fondo)
        c.create_text(m + 18, m + 14, anchor="nw", text=self.t("photos_today").replace("📸", "").strip(),
                      font=self.f(12, True), fill=p["TITULO"])
        if len(items) <= 1:                         # sin fotos de hoy: un aviso en lugar de las miniaturas
            c.create_text(m + 18, m + 50, anchor="nw", text=self.t("no_photos"), font=self.f(10),
                          fill=p["MUTED"], width=ancho - 40)
            return c
        n = min(MINIATURAS, len(items))
        mw = (ancho - 2 * 54 - (n - 1) * 10) // n   # ancho de cada miniatura
        mh = 78
        estado = {"ini": 0}

        def dibujar():
            c.delete("mini")
            miniaturas = []
            for k in range(n):
                i = (estado["ini"] + k) % len(items)
                real = self.resolver_imagen(items[i]["ruta"])
                if not real:
                    continue
                im = Efectos.redondear(ImageOps.fit(self._original(real), (mw, mh), Image.BICUBIC), 10,
                                       p["SURFACE"])
                f = ImageTk.PhotoImage(im)
                miniaturas.append(f)
                x = m + 54 + k * (mw + 10)
                tag = f"mini{k}"
                c.create_image(x, m + 44, anchor="nw", image=f, tags=("mini", tag))
                c.tag_bind(tag, "<Button-1>", lambda e, r=items[i]["ruta"]: foto_grande.mostrar(r))
                c.tag_bind(tag, "<Enter>", lambda e: c.configure(cursor="hand2"))
                c.tag_bind(tag, "<Leave>", lambda e: c.configure(cursor=""))
            # Puntos: en qué foto empieza el grupo que se está viendo
            visibles = min(len(items), 8)
            for k in range(visibles):
                color = p["ACCENT"] if k == estado["ini"] % visibles else p["PLACEHOLDER"]
                cx = m + ancho / 2 + (k - visibles / 2) * 14
                c.create_oval(cx - 4, m + alto - 18, cx + 4, m + alto - 10, fill=color, outline="", tags="mini")
            c._miniaturas = miniaturas

        def mover(d):
            estado["ini"] = (estado["ini"] + d) % len(items)
            dibujar()

        for x, d, txt in ((m + 28, -1, "‹"), (m + ancho - 28, 1, "›")):
            tag = f"flecha{d}"
            c.create_image(x, m + 44 + mh / 2, image=flecha, tags=tag)
            c.create_text(x, m + 42 + mh / 2, text=txt, fill="#FFFFFF", font=self.f(18, True), tags=tag)
            c.tag_bind(tag, "<Button-1>", lambda e, d=d: mover(d))
        dibujar()
        return c

    def _boton_trivia(self, parent, ancho, ave):
        """Botón naranja grande con degradado: "Pon a prueba tus conocimientos"."""
        texto = self.t("quiz_btn").replace("🧠", "").strip()
        fuente = self.f(14, True)
        alto = self._fuente(fuente).metrics("linespace") + 30
        c = tk.Canvas(parent, width=ancho, height=alto, bg=self.p["BG"], highlightthickness=0, bd=0,
                      cursor="hand2")
        fotos = [ImageTk.PhotoImage(Efectos.pildora_degradado(ancho, alto, a, b))
                 for a, b in (("#FF9A3D", "#FF6A1A"), ("#FFAE5C", "#FF7D33"))]
        c._fotos = fotos
        fig = c.create_image(0, 0, anchor="nw", image=fotos[0])
        c.create_text(ancho / 2, alto / 2, text=texto, font=fuente, fill="#FFFFFF")
        c.bind("<Enter>", lambda e: c.itemconfig(fig, image=fotos[1]))
        c.bind("<Leave>", lambda e: c.itemconfig(fig, image=fotos[0]))
        c.bind("<Button-1>", lambda e: self.ir("trivia", ave))
        c._voz = texto
        return c

    def subtitular(self, ave):
        """Accesibilidad: muestra un subtítulo cuando suena el canto (si está activado)."""
        if self.subtitulos:
            self.toast_msg(f"{self.t('caption_text')} {ave['nombre']}", 6000)
