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
import os
import tkinter as tk
import tkinter.font as tkfont

from PIL import Image, ImageOps, ImageTk

import Estilo
from Config import BASE_DIR, CARPETA_IMAGENES, RUTA_LOGO
from Componentes.Widgets import GrillaResponsive
from Negocio.Aves import AVES


# Tamaño máximo de las cachés de imágenes (al superarlo se vacían)
MAX_FOTOS_LISTAS = 160      # fotos ya recortadas a un tamaño (PhotoImage)
MAX_ORIGINALES = 30         # fotos originales decodificadas
ALTO_LOGO = 46              # alto del logo de Colbún en el encabezado (px)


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
        """Logo de Colbún escalado a ALTO_LOGO (se carga una sola vez)."""
        if self._logo is None and os.path.isfile(RUTA_LOGO):
            try:
                im = Image.open(RUTA_LOGO).convert("RGBA")
                im = im.resize((int(im.width * ALTO_LOGO / im.height), ALTO_LOGO), Image.LANCZOS)
                self._logo = ImageTk.PhotoImage(im)
            except Exception as error:
                print(f"[AVISO] No se pudo cargar el logo: {error}")
        return self._logo

    def header(self):
        """Barra superior: menú a la izquierda; voz, idioma y logo a la derecha."""
        p = self.p
        h = tk.Frame(self.root, bg=p["SURFACE"], padx=18, pady=10)
        h.pack(fill="x")
        # Qué botón del menú se marca como activo (la ficha y la trivia cuentan como Inicio)
        if self.vista in ("ave", "trivia"):
            activo = "inicio"
        elif self.vista.startswith(("config", "admin")):
            activo = "config"
        else:
            activo = self.vista

        # Menú. Con la ventana angosta (modo compacto) solo se muestran los íconos.
        nav = tk.Frame(h, bg=p["SURFACE"])
        nav.pack(side="left")
        for icono, clave, destino in (("⌂", "nav_home", "inicio"), ("🐦", "nav_today", "historial"),
                                      ("📹", "nav_live", "camara"), ("⚙", "nav_settings", "config")):
            texto = icono if self._compacto else f"{icono}  {self.t(clave)}"
            estilo = "primario" if destino == activo else "fantasma"
            # La cámara en vivo no es una pantalla: abre su propia ventana
            comando = self.abrir_camara if destino == "camara" else (lambda d=destino: self.ir(d))
            self.boton(nav, texto, comando, estilo, tam=11,
                       padx=14 if self._compacto else 18).pack(side="left", padx=3)

        # Derecha (según el manual de marca el logo va arriba a la derecha)
        der = tk.Frame(h, bg=p["SURFACE"])
        der.pack(side="right")
        logo = self._cargar_logo()
        marco_logo = tk.Frame(der, bg="#FFFFFF", padx=8, pady=4)   # fondo blanco: el logo es gris
        marco_logo.pack(side="right", padx=(14, 0))
        if logo:
            etiqueta = tk.Label(marco_logo, image=logo, bg="#FFFFFF")
            etiqueta.image = logo
            etiqueta.pack()
        else:
            tk.Label(marco_logo, text="Colbún", bg="#FFFFFF", fg=Estilo.GRIS,
                     font=self.f(16, titulo=True)).pack()
        # Botones de voz e idioma (en modo compacto, "🔊 Voz: Sí" queda como "🔊 Voz")
        voz = self.t("voice_on") if self.narrar else self.t("voice_off")
        if self._compacto:
            voz = voz.split(":")[0]
        self.boton(der, voz, self.alternar_voz, "primario" if self.narrar else "suave",
                   tam=10).pack(side="right")
        self.boton(der, "🌐 " + self.t("lang_btn"), self.alternar_idioma, "suave",
                   tam=10).pack(side="right", padx=(0, 8))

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
    def hero(self, parent, ancho, titulo, subtitulo, boton=None):
        """Banda de título con degradado a 45° (azul de marca). Todo va dibujado en un
        solo canvas (texto y botón incluidos): así el desplazamiento es mucho más fluido."""
        p = self.p
        c = tk.Canvas(parent, width=ancho, height=100, highlightthickness=0, bd=0, bg=p["BG"])
        # Título y subtítulo (cada uno se ubica justo debajo del anterior)
        t = c.create_text(28, 26, anchor="nw", text=titulo, fill="#FFFFFF",
                          font=self.f(20, titulo=True), width=max(200, ancho - 56))
        fin = c.bbox(t)[3]
        s = c.create_text(28, fin + 8, anchor="nw", text=subtitulo, fill="#FFFFFF",
                          font=self.f(11), width=max(200, ancho - 56))
        fin = c.bbox(s)[3]
        # Botón naranja opcional, dibujado como rectángulo + texto con la etiqueta "btn"
        if boton:
            texto, comando = boton
            tid = c.create_text(0, 0, text=texto, font=self.f(11, True), fill=p["ON_CTA"],
                                anchor="nw", tags="btn")
            x1, y1, x2, y2 = c.bbox(tid)
            bx, by = 28, fin + 14
            rect = c.create_rectangle(bx, by, bx + (x2 - x1) + 36, by + (y2 - y1) + 20,
                                      fill=p["CTA"], outline="", tags="btn")
            c.coords(tid, bx + 18, by + 10)
            c.tag_raise(tid)
            fin = by + (y2 - y1) + 20
            hov = Estilo.hover_de(p["CTA"])
            voz = self._limpiar_voz(texto)

            def entrar(_):
                c.itemconfig(rect, fill=hov)
                c.configure(cursor="hand2")
                self._programar_voz(voz)

            def salir(_):
                c.itemconfig(rect, fill=p["CTA"])
                c.configure(cursor="")

            c.tag_bind("btn", "<Enter>", entrar)
            c.tag_bind("btn", "<Leave>", salir)
            c.tag_bind("btn", "<Button-1>", lambda e: comando())
        # El alto final depende de cuántas líneas ocupó el texto
        alto = fin + 26
        c.configure(height=alto)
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
        c.tag_lower(fondo)                          # el degradado va detrás de todo
        return c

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

    def _tarjeta(self, parent, w, h, ave, comando, ruta_foto, badge, textos, voz):
        """Tarjeta con foto arriba y textos abajo. `textos`: [(texto, fuente, color, líneas_máx)].
        Las líneas reservadas son fijas, así todas las tarjetas de una grilla miden lo mismo."""
        p = self.p
        # 1) Se calcula dónde va cada bloque de texto y el alto total de la tarjeta
        bloques, y = [], 12
        for texto, spec, color, maxlin in textos:
            fuente = self._fuente(spec)
            alto_linea = fuente.metrics("linespace")
            bloques.append((self._lineas(texto, fuente, w - 24, maxlin), spec, color, y, alto_linea))
            y += alto_linea * maxlin + 4
        total = h + y + 8 + 5                       # foto + textos + margen + franja de color
        # 2) Se dibuja: fondo, foto (o marcador), etiqueta, textos, franja y borde
        c = tk.Canvas(parent, width=w, height=total, bg=p["SURFACE"], highlightthickness=0, bd=0,
                      cursor="hand2")
        c.create_rectangle(0, 0, w, total, fill=p["SURFACE"], outline="", tags="fondo")
        foto = self.foto(ruta_foto, w, h)
        if foto:
            c.create_image(0, 0, anchor="nw", image=foto)
            c.image = foto
        else:
            c.create_rectangle(0, 0, w, h, fill=p["PLACEHOLDER"], outline="")
            c.create_text(w / 2, h / 2, text="🖼", font=self.f(28), fill=p["MUTED"])
        if badge:                                   # etiqueta verde sobre la foto ("Vista hoy")
            tid = c.create_text(18, 14, anchor="nw", text=badge, font=self.f(9, True), fill=p["ON_OK"])
            x1, y1, x2, y2 = c.bbox(tid)
            rect = c.create_rectangle(10, 10, x2 + 8, y2 + 4, fill=p["OK"], outline="")
            c.tag_lower(rect, tid)
        for lineas, spec, color, y0, alto_linea in bloques:
            for k, linea in enumerate(lineas):
                c.create_text(12, h + y0 + k * alto_linea, anchor="nw", text=linea, font=spec, fill=color)
        # Franja inferior: los colores de la marca se van alternando entre tarjetas
        indice = AVES.index(ave) if ave in AVES else 0
        c.create_rectangle(0, total - 5, w, total, fill=(p["C1"], p["C2"], p["C3"])[indice % 3], outline="")
        c.create_rectangle(1, 1, w - 1, total - 1, outline=p["BORDER"], width=2, tags="borde")

        # 3) Efecto al pasar el mouse y acción al tocar
        def entrar(_):
            c.itemconfig("borde", outline=p["ACCENT"])
            c.itemconfig("fondo", fill=p["HOVER"])

        def salir(_):
            c.itemconfig("borde", outline=p["BORDER"])
            c.itemconfig("fondo", fill=p["SURFACE"])

        c.bind("<Enter>", entrar, add="+")
        c.bind("<Leave>", salir, add="+")
        c.bind("<Button-1>", lambda e: comando())
        c._voz = voz                                # lo que dice el narrador (ver Vistas/Narracion.py)
        return c

    def tarjeta_ave(self, parent, ave, w, h, comando, sub=None, badge=None):
        """Tarjeta de un ave: nombre (2 líneas) y nombre científico o `sub` (1 línea)."""
        p = self.p
        textos = [(ave["nombre"], self.f(13, True), p["TEXT"], 2),
                  (sub or ave["cientifico"], self.f(9, italic=not sub), p["MUTED"], 1)]
        return self._tarjeta(parent, w, h, ave, comando, ave["imagen"], badge, textos, ave["nombre"])

    def tarjeta_avistamiento(self, parent, item, w, h):
        """Tarjeta de 'Aves de hoy': foto del día, nombre, última vez, cuántas veces y dato curioso."""
        p = self.p
        ave, veces = item["ave"], item["veces"]
        badge = self.t("seen_once") if veces == 1 else self.t("seen_times").format(n=veces)
        textos = [(ave["nombre"], self.f(13, True), p["TEXT"], 2),
                  (f"🕒  {self.t('last_seen')} {self.hora(item['ultima'])}", self.f(10), p["MUTED"], 2)]
        if ave["dato"]:
            textos.append(("💡 " + ave["dato"], self.f(9), p["TEXT"], 3))
        # Foto de hoy si existe; si no, la foto de referencia del ave
        foto = item["foto"] if self.resolver_imagen(item["foto"]) else ave["imagen"]
        return self._tarjeta(parent, w, h, ave, lambda: self.ir("ave", ave), foto, badge, textos,
                             ave["nombre"])

    def _pagina_con_grilla(self, items, crear, titulo, subtitulo, boton=None, minimo=210):
        """Página desplazable: banda de título + grilla responsive. Devuelve (pagina, grilla)."""
        p = self.p
        cont = self._scroll()
        pagina = cont.interior
        # hero_box: banda de título · extra: espacio libre para la vista · grilla: tarjetas
        hero_box = tk.Frame(pagina, bg=p["BG"])
        hero_box.pack(fill="x", padx=24, pady=(20, 0))
        extra = tk.Frame(pagina, bg=p["BG"])
        extra.pack(fill="x", padx=24)
        grilla = GrillaResponsive(pagina, p["BG"], items, crear, minimo=minimo)
        grilla.marco.pack(fill="x", padx=24, pady=(10, 24))
        estado = {"ancho": 0}

        def aplicar(ancho):
            # La banda de título solo se redibuja si el ancho cambió más de 20 px
            if abs(ancho - estado["ancho"]) > 20:
                estado["ancho"] = ancho
                for hijo in hero_box.winfo_children():
                    hijo.destroy()
                self.hero(hero_box, ancho - 48, titulo, subtitulo, boton).pack()
            grilla.ajustar(ancho)

        def al_cambiar(e):
            # Al redimensionar se espera 120 ms a que el usuario termine antes de rearmar
            if self._job_ancho:
                self.app.after_cancel(self._job_ancho)
            self._job_ancho = self.app.after(120, lambda: aplicar(cont.visor.winfo_width()))

        cont.visor.bind("<Configure>", al_cambiar, add="+")
        aplicar(max(400, self.app.winfo_width() - 20))   # primer dibujo con un ancho estimado
        return extra, grilla
