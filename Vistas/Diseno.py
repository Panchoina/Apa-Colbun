# =====================================================================
# Vistas/Diseno.py — bloques visuales compartidos por todas las pantallas.
#
# Contiene, por secciones:
#   Imágenes    resolver rutas y cargar fotos ya recortadas (con caché)
#   Controles   botón con efecto al pasar el mouse y aviso temporal ("toast")
#   Encabezado  menú, botones de idioma y voz, logo y franja de colores de la marca
#   Bloques     banda de título con degradado, tarjetas de aves y página con grilla
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import datetime
import math
import os
import tkinter as tk
import tkinter.font as tkfont

from PIL import Image, ImageOps, ImageTk

import Estilo
from Config import BASE_DIR, CARPETA_IMAGENES, RUTA_LOGO
from Componentes import Efectos
from Componentes.Widgets import GrillaResponsive


# Tamaño máximo de las cachés de imágenes (al superarlo se vacían)
MAX_FOTOS_LISTAS = 160      # fotos ya recortadas a un tamaño (PhotoImage)
MAX_ORIGINALES = 30         # fotos originales decodificadas
ALTO_LOGO = 46              # alto del logo de Colbún en el encabezado (px)
RADIO_TARJETA = 14          # esquinas redondeadas de las tarjetas (px)
MARGEN_TARJETA = 8          # espacio alrededor de cada tarjeta para su sombra (px)
PASO_HERO_MS = 33           # cada cuánto se mueve la foto de portada (~30 cuadros por segundo)
VIAJE_HERO_S = 9            # segundos que tarda la foto en ir de un lado al otro
EXTRA_HERO = 0.22           # la foto es un 22 % más ancha que la portada (lo que se desliza)


class Diseno:
    """Bloques visuales que usan todas las pantallas."""

    # =================================================================
    # Imágenes
    # =================================================================
    def resolver_imagen(self, ruta):
        """Ruta real de una imagen (o None si no existe)."""
        if not ruta:
            return None
        if os.path.isabs(ruta):
            candidatos = [ruta]
        else:   # imagen del catálogo (Style/Image) o captura guardada (Capturas/...)
            candidatos = [os.path.join(CARPETA_IMAGENES, ruta), os.path.join(BASE_DIR, ruta)]
        return next((c for c in candidatos if os.path.isfile(c)), None)

    def imagen_ajustada(self, ruta, w, h):
        """Igual que foto(), pero devuelve la imagen de PIL (RGB, exactamente w×h) en vez
        de la de Tk. La usa el carrusel para mezclar dos fotos en el desvanecimiento."""
        real = self.resolver_imagen(ruta)
        if not real:
            return None
        if not hasattr(self, "_ajustadas"):
            self._ajustadas = {}
        clave = (real, w, h)
        if clave not in self._ajustadas:
            if len(self._ajustadas) > 40:
                self._ajustadas.clear()
            try:
                im = self._originales.get(real)
                if im is None:
                    if len(self._originales) > MAX_ORIGINALES:
                        self._originales.clear()
                    im = Image.open(real)
                    im.draft("RGB", (w * 2, h * 2))      # JPEG: decodifica a menor tamaño
                    im = self._originales[real] = im.convert("RGB")
                self._ajustadas[clave] = ImageOps.fit(im, (w, h), Image.BICUBIC)
            except Exception as e:
                print(f"[ERROR] No se pudo cargar la imagen '{real}': {e}")
                self._ajustadas[clave] = None
        return self._ajustadas[clave]

    def foto(self, ruta, w, h):
        """Imagen ajustada exactamente a w×h (recorta el sobrante, no deforma)."""
        real = self.resolver_imagen(ruta)
        if not real:
            return None
        clave = (real, w, h)
        if clave not in self._imgs:                 # no está en caché: se prepara una vez
            if len(self._imgs) > MAX_FOTOS_LISTAS:
                self._imgs.clear()
            try:
                im = self._originales.get(real)
                if im is None:
                    if len(self._originales) > MAX_ORIGINALES:
                        self._originales.clear()
                    im = Image.open(real)
                    im.draft("RGB", (w * 2, h * 2))      # JPEG: decodifica a menor tamaño
                    im = self._originales[real] = im.convert("RGB")
                self._imgs[clave] = ImageTk.PhotoImage(ImageOps.fit(im, (w, h), Image.BICUBIC))
            except Exception as e:
                print(f"[ERROR] No se pudo cargar la imagen '{real}': {e}")
                self._imgs[clave] = None
        return self._imgs[clave]

    # =================================================================
    # Controles
    # =================================================================
    def boton(self, parent, texto, comando, estilo="primario", tam=11, **kw):
        """Botón plano de la marca. Estilos: primario (azul), cta (naranja),
        suave (celeste) y fantasma (sin fondo). `kw` permite cambiar cualquier opción."""
        p = self.p
        colores = {"primario": (p["ACCENT"], p["ON_ACCENT"]), "cta": (p["CTA"], p["ON_CTA"]),
                   "suave": (p["HOVER"], p["TEXT"]), "fantasma": (p["SURFACE"], p["TEXT"])}
        bg, fg = colores[estilo]
        hov = Estilo.hover_de(bg)                   # color al pasar el mouse
        opciones = dict(text=texto, command=comando, bg=bg, fg=fg, activebackground=hov,
                        activeforeground=fg, relief="flat", bd=0, highlightthickness=2,
                        highlightbackground=bg, highlightcolor=p["TEXT"], cursor="hand2",
                        padx=18, pady=10, font=self.f(tam, True))
        opciones.update(kw)
        b = tk.Button(parent, **opciones)

        # Efecto al pasar el mouse (solo si el botón está habilitado)
        def entrar(_):
            if str(b["state"]) == "normal":
                b.configure(bg=hov, highlightbackground=hov)

        def salir(_):
            if str(b["state"]) == "normal":
                b.configure(bg=bg, highlightbackground=bg)

        b.bind("<Enter>", entrar)
        b.bind("<Leave>", salir)
        return b

    def toast_msg(self, texto, ms=3500):
        """Mensaje temporal en la parte inferior (avisos y subtítulos de sonido)."""
        self.toast.configure(text=texto)
        self.toast.place(relx=0.5, rely=1.0, y=-24, anchor="s")
        self.toast.lift()
        if self._job_toast:
            self.app.after_cancel(self._job_toast)
        self._job_toast = self.app.after(ms, self.toast.place_forget)

    # =================================================================
    # Encabezado
    # =================================================================
    def _cargar_logo(self):
        """Logo de Colbún según el manual de marca (1.4.4, fondos sólidos o fotográficos):
        - normal y oscuro: espiral a color con el texto en blanco;
        - alto contraste: versión a una tinta, todo en blanco.
        Se carga una vez por versión."""
        version = "una_tinta" if self.contraste else "color"
        if not isinstance(self._logo, dict):
            self._logo = {}
        if version not in self._logo and os.path.isfile(RUTA_LOGO):
            try:
                if version == "una_tinta":
                    img = Efectos.logo_una_tinta(RUTA_LOGO, ALTO_LOGO)
                else:
                    img = Efectos.logo_para_fondo_oscuro(RUTA_LOGO, ALTO_LOGO)
                self._logo[version] = ImageTk.PhotoImage(img)
            except Exception as error:
                print(f"[AVISO] No se pudo cargar el logo: {error}")
        return self._logo.get(version)

    def pildora(self, parent, texto, comando, color, color_texto, fondo, tam=11, padx=18, pady=9,
                borde=None, degradado=None, voz=None):
        """Botón con forma de píldora (bordes redondos suaves), dibujado en un Canvas.
        `fondo`: color de lo que hay detrás. `borde`: solo contorno (sin relleno).
        `degradado`: (color_a, color_b) para un relleno con degradado horizontal."""
        fuente = self.f(tam, True)
        medida = self._fuente(fuente)
        ancho = medida.measure(texto) + 2 * padx
        alto = medida.metrics("linespace") + 2 * pady
        c = tk.Canvas(parent, width=ancho, height=alto, bg=fondo, highlightthickness=0, bd=0, cursor="hand2")
        hover = Estilo.hover_de(color)

        def imagen(col):
            if degradado:
                a, b = degradado if col == color else (Estilo.hover_de(degradado[0]), Estilo.hover_de(degradado[1]))
                return Efectos.pildora_degradado(ancho, alto, a, b)
            if borde:                                   # contorno: píldora del borde con el fondo adentro
                exterior = Efectos.pildora(ancho, alto, borde)
                interior = Efectos.pildora(ancho - 4, alto - 4, col)
                im = exterior.copy()
                im.paste(interior, (2, 2), interior)
                return im
            return Efectos.pildora(ancho, alto, col)

        fotos = [ImageTk.PhotoImage(imagen(color)), ImageTk.PhotoImage(imagen(hover))]
        c._fotos = fotos                                # que Python no las borre de memoria
        fig = c.create_image(0, 0, anchor="nw", image=fotos[0])
        c.create_text(ancho / 2, alto / 2, text=texto, font=fuente, fill=color_texto)
        c.bind("<Enter>", lambda e: c.itemconfig(fig, image=fotos[1]))
        c.bind("<Leave>", lambda e: c.itemconfig(fig, image=fotos[0]))
        c.bind("<Button-1>", lambda e: comando())
        c._voz = voz or self._limpiar_voz(texto)        # lo que dice el narrador
        return c

    def header(self):
        """Menú superior azul oscuro (diseño Canva): píldoras de navegación a la izquierda;
        idioma, voz y logo de Colbún a la derecha."""
        p = self.p
        h = tk.Frame(self.root, bg=p["NAV"], padx=18, pady=10)
        h.pack(fill="x")
        # Qué botón del menú se marca como activo (la ficha y la trivia cuentan como Inicio)
        if self.vista in ("ave", "trivia"):
            activo = "inicio"
        elif self.vista.startswith(("config", "admin")):
            activo = "config"
        else:
            activo = self.vista

        # Menú. Con la ventana angosta (modo compacto) solo se muestran los íconos.
        nav = tk.Frame(h, bg=p["NAV"])
        nav.pack(side="left")
        # (La cámara en vivo no está en el menú: su ventana se abre sola al iniciar la app)
        for icono, clave, destino in (("⌂", "nav_home", "inicio"), ("🔭", "nav_today", "historial"),
                                      ("⚙", "nav_settings", "config")):
            texto = icono if self._compacto else f"{icono}  {self.t(clave)}"
            elegido = destino == activo
            comando = lambda d=destino: self.ir(d)
            self.pildora(nav, texto, comando, p["NAV_ACT"] if elegido else p["NAV"],
                         "#000000" if elegido and self.contraste else p["NAV_TXT"], p["NAV"],
                         tam=11, padx=14 if self._compacto else 18).pack(side="left", padx=2)

        # Derecha (según el manual de marca el logo va arriba a la derecha)
        der = tk.Frame(h, bg=p["NAV"])
        der.pack(side="right")
        logo = self._cargar_logo()
        if logo:
            etiqueta = tk.Label(der, image=logo, bg=p["NAV"])
            etiqueta.image = logo
            etiqueta.pack(side="right", padx=(16, 0))
        else:
            tk.Label(der, text="Colbún", bg=p["NAV"], fg=p["NAV_TXT"],
                     font=self.f(16, titulo=True)).pack(side="right", padx=(16, 0))
        # Botones de voz e idioma: píldoras de contorno (en modo compacto, "🔊 Voz: Sí" -> "🔊 Voz")
        voz = self.t("voice_on") if self.narrar else self.t("voice_off")
        if self._compacto:
            voz = voz.split(":")[0]
        self.pildora(der, voz, self.alternar_voz, p["NAV_ACT"] if self.narrar else p["NAV"],
                     p["NAV_TXT"], p["NAV"], tam=10, padx=14, pady=7,
                     borde=None if self.narrar else p["NAV_ACT"]).pack(side="right")
        self.pildora(der, "🌐 " + self.t("lang_btn"), self.alternar_idioma, p["NAV"], p["NAV_TXT"],
                     p["NAV"], tam=10, padx=14, pady=7, borde=p["NAV_ACT"]).pack(side="right", padx=(0, 8))

    def franja(self):
        """Franja decorativa bajo el encabezado: tres tercios con los colores de la marca."""
        p = self.p
        c = tk.Canvas(self.root, height=5, highlightthickness=0, bd=0, bg=p["SURFACE"])
        c.pack(fill="x")

        def dibujar(e):                             # se redibuja cada vez que cambia el ancho
            c.delete("all")
            tercio = e.width / 3
            for i, color in enumerate((p["C1"], p["C2"], p["C3"])):
                c.create_rectangle(i * tercio, 0, (i + 1) * tercio + 1, 5, fill=color, width=0)

        c.bind("<Configure>", dibujar)

    # =================================================================
    # Bloques
    # =================================================================
    def hero(self, parent, ancho, titulo, subtitulo, boton=None, foto=None):
        """Banda de título. Con `foto`, usa esa foto de fondo (oscurecida a la izquierda
        para que el texto se lea) y la desplaza muy lento de lado a lado. Sin foto, usa
        el degradado azul a 45° del manual de marca.
        Todo va en un solo Canvas (texto y botón incluidos): así el scroll es fluido."""
        p = self.p
        real = self.resolver_imagen(foto) if foto else None
        c = tk.Canvas(parent, width=ancho, height=100, highlightthickness=0, bd=0, bg=p["BG"])
        sombra_txt = "#06161E"                      # sombra del texto sobre la foto
        x_txt = 34 if real else 28
        # Título y subtítulo (cada uno se ubica justo debajo del anterior).
        # Sobre la foto, cada texto se dibuja dos veces: una sombra oscura y el texto blanco.
        y = 34 if real else 26
        ids = []
        for texto, fuente, color in ((titulo, self.f(22 if real else 20, titulo=True), "#FFFFFF"),
                                     (subtitulo, self.f(12 if real else 11), "#DDF3FA")):
            ancho_txt = max(200, int(ancho * (0.6 if real else 1)) - 56)
            if real:
                c.create_text(x_txt + 1, y + 1, anchor="nw", text=texto, fill=sombra_txt,
                              font=fuente, width=ancho_txt, tags="texto")
            t = c.create_text(x_txt, y, anchor="nw", text=texto, fill=color, font=fuente,
                              width=ancho_txt, tags="texto")
            ids.append(t)
            y = c.bbox(t)[3] + 8
        fin = y - 8
        # Botón naranja opcional (píldora), dibujado como rectángulo + texto con la etiqueta "btn"
        if boton:
            texto, comando = boton
            tid = c.create_text(0, 0, text=texto, font=self.f(11, True), fill=p["ON_CTA"],
                                anchor="nw", tags="btn")
            x1, y1, x2, y2 = c.bbox(tid)
            bx, by = x_txt, fin + 16
            bw, bh = (x2 - x1) + 36, (y2 - y1) + 18
            pildora = ImageTk.PhotoImage(Efectos.pildora(bw, bh, p["CTA"]))
            pildora_hov = ImageTk.PhotoImage(Efectos.pildora(bw, bh, Estilo.hover_de(p["CTA"])))
            rect = c.create_image(bx, by, anchor="nw", image=pildora, tags="btn")
            c.coords(tid, bx + 18, by + 9)
            c.tag_raise(tid)
            c._pildoras = (pildora, pildora_hov)    # que Python no las borre de memoria
            fin = by + bh
            voz = self._limpiar_voz(texto)

            def entrar(_):
                c.itemconfig(rect, image=pildora_hov)
                c.configure(cursor="hand2")
                self._programar_voz(voz)

            def salir(_):
                c.itemconfig(rect, image=pildora)
                c.configure(cursor="")

            c.tag_bind("btn", "<Enter>", entrar)
            c.tag_bind("btn", "<Leave>", salir)
            c.tag_bind("btn", "<Button-1>", lambda e: comando())
        # El alto final depende de cuántas líneas ocupó el texto (con foto, mínimo 230 px)
        alto = max(230, fin + 40) if real else fin + 26
        c.configure(height=alto)

        if real:
            self._fondo_hero_foto(c, real, ancho, alto)
        else:
            # Fondo degradado a 45° (manual de marca). Se guarda en caché por tamaño y color.
            clave = (ancho, alto, p["HERO_A"], p["HERO_B"])
            if clave not in self._degradados:
                if len(self._degradados) > 12:
                    self._degradados.clear()
                self._degradados[clave] = ImageTk.PhotoImage(
                    Estilo.degradado(ancho, alto, p["HERO_A"], p["HERO_B"]))
            grad = self._degradados[clave]
            c.image = grad
            fondo = c.create_image(0, 0, anchor="nw", image=grad)
            c.tag_lower(fondo)                      # el degradado va detrás de todo
        return c

    def _fondo_hero_foto(self, c, real, ancho, alto, ola=False):
        """Foto de fondo más ancha que la banda (EXTRA_HERO), que se desliza lento de lado
        a lado (efecto "Ken Burns"). Esquinas redondeadas, o con `ola=True` el borde de
        abajo ondulado como agua (portada del inicio, diseño Canva)."""
        p = self.p
        extra = int(ancho * EXTRA_HERO)
        clave = ("hero", real, ancho, alto, p["BG"], ola)
        if clave not in self._degradados:
            if len(self._degradados) > 12:
                self._degradados.clear()
            im = self._original(real)
            im = ImageOps.fit(im, (ancho + extra, alto), Image.LANCZOS, centering=(0.5, 0.4))
            im = Efectos.oscurecer_para_texto(im, 0.78)
            self._degradados[clave] = im            # se guarda la imagen de Pillow (sin redondear)
        base = self._degradados[clave]
        # Una sola foto (más ancha que la banda) que se mueve PIXEL A PIXEL con c.coords:
        # así el movimiento es fluido (~30 cuadros por segundo) y no hay que preparar
        # decenas de imágenes. Encima va una capa fija con el color de la página donde la
        # foto no debe verse (esquinas redondeadas o la ola), así el borde no se mueve.
        foto = ImageTk.PhotoImage(base)
        mascara = Efectos.mascara_ola(ancho, alto) if ola else Efectos.mascara_redondeada(ancho, alto, 18)
        tapa = Image.new("RGBA", (ancho, alto), Efectos._hex(p["BG"]) + (255,))
        tapa.putalpha(ImageOps.invert(mascara))        # opaca afuera de la forma, transparente adentro
        tapa = ImageTk.PhotoImage(tapa)
        c._cuadros = (foto, tapa)                      # que Python no las borre de memoria
        img = c.create_image(0, 0, anchor="nw", image=foto)
        borde = c.create_image(0, 0, anchor="nw", image=tapa)
        c.tag_lower(borde)
        c.tag_lower(img)                               # orden: foto, borde fijo y encima el resto

        # Vaivén suave: la posición sigue una curva coseno (frena en los extremos y
        # cambia de sentido sin saltos). Un viaje completo dura VIAJE_HERO_S segundos.
        pasos_viaje = max(1, int(VIAJE_HERO_S * 1000 / PASO_HERO_MS))
        estado = {"i": 0, "x": 0}

        def paso():
            try:
                if not c.winfo_exists():
                    return
                estado["i"] += 1
                fase = (estado["i"] % (2 * pasos_viaje)) / pasos_viaje      # 0 → 2
                x = round(extra * (1 - math.cos(math.pi * fase)) / 2)
                if x != estado["x"]:                   # solo se redibuja si cambió de pixel
                    c.move(img, estado["x"] - x, 0)
                    estado["x"] = x
                self.app.after(PASO_HERO_MS, paso)  # en la ventana principal (ver Efectos.animar)
            except tk.TclError:
                pass

        self.app.after(PASO_HERO_MS, paso)

    def medalla(self, c, cx, cy, r, tags=()):
        """Medalla del pasaporte: círculo naranja con borde blanco y un ave en vuelo."""
        p = self.p
        foto = ImageTk.PhotoImage(Efectos.medalla_ave(2 * r, p["CTA"]))
        c._medalla = foto                           # que Python no la borre de memoria
        c.create_image(cx, cy, image=foto, tags=tags)

    # =================================================================
    # Piezas del diseño Figma (tarjetas redondeadas, chips, interruptores)
    # =================================================================
    def tarjeta_redonda(self, parent, color=None, radio=22, pad=(26, 22), fondo=None, borde=None,
                        ancho=None, alto=None):
        """Tarjeta con esquinas redondeadas y sombra suave que se ajusta a su contenido.
        Devuelve (canvas, interior): se empaqueta el canvas y se agregan widgets al interior.
        Con `ancho`/`alto` el interior tiene tamaño fijo (por ejemplo, tarjetas de una grilla)."""
        p = self.p
        color = color or p["SURFACE"]
        fondo = fondo or p["BG"]
        m = 8                                           # margen para la sombra
        ins = int(radio * 0.3) + 2                      # el interior no tapa las esquinas redondeadas
        c = tk.Canvas(parent, bg=fondo, highlightthickness=0, bd=0)
        fig = c.create_image(0, 0, anchor="nw")
        interior = tk.Frame(c, bg=color, padx=pad[0], pady=pad[1])
        if ancho and alto:
            interior.configure(width=ancho, height=alto)
            interior.pack_propagate(False)
            interior.grid_propagate(False)
        c.create_window(m + ins, m + ins, anchor="nw", window=interior)
        estado = {"tam": None}

        def ajustar(_=None):
            w, h = interior.winfo_reqwidth() + 2 * ins, interior.winfo_reqheight() + 2 * ins
            if (w, h) == estado["tam"] or w < 20:
                return
            estado["tam"] = (w, h)
            foto = ImageTk.PhotoImage(Efectos.fondo_tarjeta(w, h, radio, color, borde or color, fondo, m))
            c._foto = foto                              # que Python no la borre de memoria
            c.itemconfig(fig, image=foto)
            c.configure(width=w + 2 * m, height=h + 2 * m)

        interior.bind("<Configure>", ajustar, add="+")
        c.after_idle(ajustar)
        return c, interior

    def chip(self, parent, icono, texto, color, fondo=None, oscuro=False, tam=11):
        """Píldora blanca (o oscura) con un círculo de color y un texto (datos del día)."""
        p = self.p
        fondo = fondo or p["BG"]
        relleno = "#1F3246" if oscuro else p["SURFACE"]
        fuente = self.f(tam, True)
        alto = 46
        ancho = self._fuente(fuente).measure(texto) + 76
        c = tk.Canvas(parent, width=ancho, height=alto, bg=fondo, highlightthickness=0, bd=0)
        pil = ImageTk.PhotoImage(Efectos.pildora(ancho, alto, relleno))
        circ = ImageTk.PhotoImage(Efectos.circulo(32, color))
        c._fotos = (pil, circ)
        c.create_image(0, 0, anchor="nw", image=pil)
        c.create_image(25, alto / 2, image=circ)
        c.create_text(25, alto / 2, text=icono, fill="#FFFFFF", font=(self.fuentes["texto"], 12, "bold"))
        c.create_text(50, alto / 2, anchor="w", text=texto, font=fuente,
                      fill="#EAF2F7" if oscuro else p["TITULO"])
        c._voz = self._limpiar_voz(texto)
        return c

    def interruptor_movil(self, parent, variable, comando, fondo):
        """Interruptor tipo celular: verde con el círculo a la derecha si está activado."""
        p = self.p
        c = tk.Canvas(parent, width=64, height=34, bg=fondo, highlightthickness=0, bd=0, cursor="hand2")

        def dibujar():
            c.delete("all")
            si = bool(variable.get())
            pista = ImageTk.PhotoImage(Efectos.barra(64, 34, p["OK"] if si else p["PLACEHOLDER"]))
            perilla = ImageTk.PhotoImage(Efectos.circulo(26, "#FFFFFF"))
            c._fotos = (pista, perilla)
            c.create_image(0, 0, anchor="nw", image=pista)
            c.create_image(47 if si else 17, 17, image=perilla)

        def alternar(_=None):
            variable.set(not variable.get())
            dibujar()
            comando()

        c.bind("<Button-1>", alternar)
        c._voz = "on" if variable.get() else "off"
        dibujar()
        return c

    def segmentado(self, parent, variable, opciones, comando, fondo, tam=10):
        """Grupo de píldoras para elegir una opción (la elegida en azul)."""
        p = self.p
        fila = tk.Frame(parent, bg=fondo)
        for valor, texto in opciones:
            elegido = variable.get() == valor
            self.pildora(fila, texto, lambda v=valor: (variable.set(v), comando()),
                         p["ACCENT"] if elegido else p["HOVER"], p["ON_ACCENT"] if elegido else p["TITULO"],
                         fondo, tam=tam, padx=14, pady=7).pack(side="left", padx=(0, 6))
        return fila

    def _original(self, real):
        """Foto original ya decodificada (desde la caché si se cargó antes)."""
        im = self._originales.get(real)
        if im is None:
            im = Image.open(real)
            im.draft("RGB", (1600, 1200))
            im = self._originales[real] = im.convert("RGB")
        return im

    # ---------- Tarjetas (cada una es un solo Canvas: menos widgets = scroll más fluido) ----------
    def _fuente(self, spec):
        """Objeto Font (en caché) para poder medir cuánto ocupa un texto."""
        if spec not in self._fuentes_tk:
            self._fuentes_tk[spec] = tkfont.Font(font=spec)
        return self._fuentes_tk[spec]

    @staticmethod
    def _lineas(texto, fuente, ancho, maxlin):
        """Parte el texto en líneas que caben en `ancho`; si sobran, termina con «…»."""
        lineas, actual = [], ""
        for palabra in str(texto).split():
            prueba = (actual + " " + palabra).strip()
            if fuente.measure(prueba) <= ancho:
                actual = prueba
            else:
                if actual:
                    lineas.append(actual)
                actual = palabra
        if actual:
            lineas.append(actual)
        if len(lineas) > maxlin:                    # no cabe: se corta y se agregan puntos suspensivos
            lineas = lineas[:maxlin]
            ultima = lineas[-1]
            while ultima and fuente.measure(ultima + "…") > ancho:
                ultima = ultima[:-1]
            lineas[-1] = ultima.rstrip() + "…"
        return lineas

    def _foto_redondeada(self, ruta, w, h, radio=RADIO_TARJETA):
        """Foto recortada a w×h con las esquinas de arriba redondeadas (para tarjetas)."""
        real = self.resolver_imagen(ruta)
        if not real:
            return None
        clave = ("tarjeta", real, w, h, radio)
        if clave not in self._imgs:
            if len(self._imgs) > MAX_FOTOS_LISTAS:
                self._imgs.clear()
            try:
                im = ImageOps.fit(self._original(real), (w, h), Image.BICUBIC).convert("RGBA")
                # Esquinas de arriba TRANSPARENTES: así se ve la esquina redondeada de la
                # tarjeta que está debajo (antes se pintaban de blanco y la tarjeta se veía cuadrada)
                im.putalpha(Efectos.mascara_redondeada(w, h, radio, abajo=False))
                self._imgs[clave] = ImageTk.PhotoImage(im)
            except Exception as e:
                print(f"[ERROR] No se pudo cargar la imagen '{real}': {e}")
                self._imgs[clave] = None
        return self._imgs[clave]

    def _tarjeta(self, parent, w, h, ave, comando, ruta_foto, badge, textos, voz, sello=False):
        """Tarjeta redondeada con sombra: foto arriba y textos abajo.
        `textos`: [(texto, fuente, color, líneas_máx)]. Las líneas reservadas son fijas,
        así todas las tarjetas de una grilla miden lo mismo.

        Animaciones: al aparecer sube desde abajo (cada tarjeta un poco después que la
        anterior) y al pasar el mouse se eleva 3 px con una sombra más grande."""
        p, m = self.p, MARGEN_TARJETA
        # 1) Se calcula dónde va cada bloque de texto y el alto total de la tarjeta
        bloques, y = [], 12
        for texto, spec, color, maxlin in textos:
            fuente = self._fuente(spec)
            alto_linea = fuente.metrics("linespace")
            bloques.append((self._lineas(texto, fuente, w - 28, maxlin), spec, color, y, alto_linea))
            y += alto_linea * maxlin + 4
        # Pie de la tarjeta (diseño Canva): píldora "Vista hoy" a la izquierda y medalla
        # del pasaporte a la derecha (gris si todavía no se gana el sello)
        alto_pie = 40
        total = h + y + alto_pie                    # foto + textos + pie

        # 2) Fondo (tarjeta + sombra) en sus dos versiones: normal y elevada
        claves = [(w, total, RADIO_TARJETA, p["SURFACE"], b, p["BG"], m, elev)
                  for b, elev in ((p["BORDER"], False), (p["ACCENT"], True))]
        fondos = []
        for k in claves:
            if k not in self._imgs:
                self._imgs[k] = ImageTk.PhotoImage(Efectos.fondo_tarjeta(*k))
            fondos.append(self._imgs[k])
        c = tk.Canvas(parent, width=w + 2 * m, height=total + 2 * m, bg=p["BG"],
                      highlightthickness=0, bd=0, cursor="hand2")
        fondo = c.create_image(0, 0, anchor="nw", image=fondos[0])

        # 3) Contenido (todo con la etiqueta "cuerpo" para poder moverlo junto)
        foto = self._foto_redondeada(ruta_foto, w - 2, h - 1, RADIO_TARJETA - 1)
        if foto:
            c.create_image(m + 1, m + 1, anchor="nw", image=foto, tags="cuerpo")
            c.image = foto
        else:
            clave = ("sin_foto", w, h, p["PLACEHOLDER"])
            if clave not in self._imgs:               # gris con las esquinas de arriba redondeadas
                gris = Image.new("RGBA", (w - 2, h - 1), Efectos._hex(p["PLACEHOLDER"]) + (255,))
                gris.putalpha(Efectos.mascara_redondeada(w - 2, h - 1, RADIO_TARJETA - 1, abajo=False))
                self._imgs[clave] = ImageTk.PhotoImage(gris)
            c.create_image(m + 1, m + 1, anchor="nw", image=self._imgs[clave], tags="cuerpo")
            c.create_text(m + w / 2, m + h / 2, text="🖼", font=self.f(28), fill=p["MUTED"], tags="cuerpo")
        for lineas, spec, color, y0, alto_linea in bloques:
            for k, linea in enumerate(lineas):
                c.create_text(m + 14, m + h + y0 + k * alto_linea, anchor="nw", text=linea, font=spec,
                              fill=color, tags="cuerpo")
        # Pie: píldora verde con el texto (por ejemplo "Vista hoy") y medalla con un ave
        y_pie = m + total - alto_pie / 2 - 2
        figuras = c._figuras = []                   # imágenes del pie (que no se borren)
        if badge:
            fuente_pie = self.f(9, True)
            ancho_txt = self._fuente(fuente_pie).measure(badge)
            pill = ImageTk.PhotoImage(Efectos.pildora(ancho_txt + 22, 24, p["OK"]))
            figuras.append(pill)
            c.create_image(m + 12, y_pie, anchor="w", image=pill, tags="cuerpo")
            c.create_text(m + 23, y_pie, anchor="w", text=badge, font=fuente_pie, fill=p["ON_OK"],
                          tags="cuerpo")
        medalla = ImageTk.PhotoImage(Efectos.medalla_ave(30, p["CTA"] if sello else p["PLACEHOLDER"],
                                                         p["SURFACE"]))
        figuras.append(medalla)
        c.create_image(m + w - 24, y_pie, image=medalla, tags="cuerpo")

        # 4) Efecto al pasar el mouse: la tarjeta sube 3 px y su sombra crece
        estado = {"arriba": False}

        def entrar(_):
            if not estado["arriba"]:
                estado["arriba"] = True
                c.itemconfig(fondo, image=fondos[1])
                c.move("cuerpo", 0, -3)

        def salir(_):
            if estado["arriba"]:
                estado["arriba"] = False
                c.itemconfig(fondo, image=fondos[0])
                c.move("cuerpo", 0, 3)

        c.bind("<Enter>", entrar, add="+")
        c.bind("<Leave>", salir, add="+")
        c.bind("<Button-1>", lambda e: comando())
        c._voz = voz                                # lo que dice el narrador (ver Vistas/Narracion.py)

        # 5) Aparición: la tarjeta empieza oculta y 18 px más abajo; luego sube a su lugar
        orden = self._tarjetas_creadas
        self._tarjetas_creadas += 1
        c.itemconfig("all", state="hidden")
        c.move("all", 0, 18)
        desplazado = {"y": 18}

        def mover(t):
            if t > 0:
                c.itemconfig("all", state="normal")
            nuevo = round(18 * (1 - t))
            c.move("all", 0, nuevo - desplazado["y"])
            desplazado["y"] = nuevo

        Efectos.animar(c, 8, 16, mover, retraso=40 + orden * 55)
        return c

    def tarjeta_ave(self, parent, ave, w, h, comando, sub=None, badge=None, sello=False):
        """Tarjeta de un ave: nombre (2 líneas) y nombre científico o `sub` (1 línea)."""
        p = self.p
        textos = [(ave["nombre"], self.f(13, True), p["TITULO"], 2)]
        if sub:                                     # por ejemplo "Activa / Inactiva" en el panel
            textos.append((sub, self.f(9), p["MUTED"], 1))
        return self._tarjeta(parent, w, h, ave, comando, ave["imagen"], badge, textos, ave["nombre"],
                             sello=sello)

    def tarjeta_avistamiento(self, parent, item, w, h):
        """Tarjeta de 'Aves de hoy': foto del día, nombre, última vez, cuántas veces y dato curioso."""
        p = self.p
        ave, veces = item["ave"], item["veces"]
        ultima = item["ultima"]
        if getattr(self, "periodo_aves", "hoy") == "hoy":
            badge = self.t("seen_once") if veces == 1 else self.t("seen_times").format(n=veces)
        else:                                       # semana, mes o año: sin la palabra "hoy"
            badge = self.t("seen_once_p") if veces == 1 else self.t("seen_times_p").format(n=veces)
        if ultima.date() == datetime.date.today():
            cuando = f"{self.t('last_seen')} {self.hora(ultima)}"
        else:                                       # otro día: se agrega la fecha ("25 nov, 14:05")
            mes = self.t("meses")[ultima.month - 1][:3]
            fecha = f"{mes.capitalize()} {ultima.day}" if self.lang == "en" else f"{ultima.day} {mes}"
            cuando = f"{self.t('last_seen_on')} {fecha}, {self.hora(ultima)}"
        textos = [(ave["nombre"], self.f(13, True), p["TITULO"], 2),
                  (f"🕒  {cuando}", self.f(10), p["MUTED"], 2)]
        if ave["dato"]:
            textos.append(("💡 " + ave["dato"], self.f(9), p["TEXT"], 3))
        # Foto de hoy si existe; si no, la foto de referencia del ave
        foto = item["foto"] if self.resolver_imagen(item["foto"]) else ave["imagen"]
        return self._tarjeta(parent, w, h, ave, lambda: self.ir("ave", ave), foto, badge, textos,
                             ave["nombre"], sello=ave["id"] in self.sellos)

    def _pagina_con_grilla(self, items, crear, titulo, subtitulo, boton=None, minimo=210, foto=None,
                           portada=None, max_cols=4):
        """Página desplazable: banda de título + grilla responsive. Devuelve (extra, grilla).
        `foto`: imagen de fondo para la banda de título (si no, degradado azul)."""
        p = self.p
        self._tarjetas_creadas = 0                  # para que aparezcan una tras otra
        cont = self._scroll()
        pagina = cont.interior
        # hero_box: banda de título · extra: espacio libre para la vista · grilla: tarjetas
        # `portada(parent, ancho)`: banda de título propia a todo el ancho (sin márgenes)
        hero_box = tk.Frame(pagina, bg=p["BG"])
        hero_box.pack(fill="x", padx=0 if portada else 24, pady=(0 if portada else 20, 0))
        extra = tk.Frame(pagina, bg=p["BG"])
        extra.pack(fill="x", padx=24)
        grilla = GrillaResponsive(pagina, p["BG"], items, crear, minimo=minimo, max_cols=max_cols)
        grilla.marco.pack(fill="x", padx=24, pady=(10, 24))
        estado = {"ancho": 0}

        def aplicar(ancho):
            # La banda de título solo se redibuja si el ancho cambió más de 20 px
            if abs(ancho - estado["ancho"]) > 20:
                estado["ancho"] = ancho
                for hijo in hero_box.winfo_children():
                    hijo.destroy()
                if portada:
                    portada(hero_box, ancho).pack()
                else:
                    self.hero(hero_box, ancho - 48, titulo, subtitulo, boton, foto).pack()
            self._tarjetas_creadas = 0
            grilla.ajustar(ancho)

        def al_cambiar(e):
            # Al redimensionar se espera 120 ms a que el usuario termine antes de rearmar
            if self._job_ancho:
                self.app.after_cancel(self._job_ancho)
            self._job_ancho = self.app.after(120, lambda: aplicar(cont.visor.winfo_width()))

        cont.visor.bind("<Configure>", al_cambiar, add="+")
        aplicar(max(400, self.app.winfo_width() - 20))   # primer dibujo con un ancho estimado
        return extra, grilla
