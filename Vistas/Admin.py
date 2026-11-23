# =====================================================================
# Vistas/Admin.py — panel del personal.
#
# Contiene, por secciones:
#   Acceso       pantalla de usuario y contraseña
#   Lista        todas las aves (activas e inactivas) para elegir cuál editar
#   Detección    umbral de confianza, URL de la cámara y pausa entre avistamientos
#   Edición      textos en español e inglés, traducción automática, guardar y restablecer
#
# Todo lo que toca la base de datos o el traductor corre en un hilo aparte; el
# resultado vuelve a la interfaz con self.en_interfaz() (ver Interfaz.py).
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import filecmp
import os
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk

from Config import (ADMIN_PASS, ADMIN_USER, CARPETA_IMAGENES, CARPETA_SONIDOS, URL_CAMARA,
                    obtener_ruta_audio_voz)
from Negocio import Catalogo, Textos, Traductor
from Negocio.Aves import (AVES, ESTADO_ACTIVA, aplicar_textos, aplicar_idioma_catalogo,
                          cargar_catalogo, reemplazar_catalogo)


class VistaAdmin:
    """Panel del personal. Se entra desde Configuración → Zona del personal."""

    # =================================================================
    # Acceso
    # =================================================================
    def vista_admin_login(self):
        p = self.p
        caja = tk.Frame(self.contenido, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=44, pady=32)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(caja, text="🔒  " + self.t("admin_title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(pady=(0, 16))
        tk.Label(caja, text=self.t("user"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        e_user = ttk.Entry(caja, width=30)
        e_user.pack(pady=(2, 10))
        tk.Label(caja, text=self.t("password"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        e_pass = ttk.Entry(caja, width=30, show="•")       # la contraseña no se ve al escribir
        e_pass.pack(pady=(2, 16))

        def ingresar(_=None):
            # Credenciales provisorias de Config.py (pendiente: validar contra PostgreSQL)
            if e_user.get() == ADMIN_USER and e_pass.get() == ADMIN_PASS:
                self.admin = True
                self.ir("admin_aves")
            else:
                self.toast_msg("✖ " + self.t("login_error"), 3000)

        self.boton(caja, self.t("login"), ingresar, "primario").pack(fill="x")
        e_pass.bind("<Return>", ingresar)                   # Enter también ingresa
        e_user.bind("<Return>", ingresar)
        e_user.focus_set()

    # =================================================================
    # Lista de aves
    # =================================================================
    def vista_admin_aves(self):
        """Grilla con todas las aves; bajo el nombre dice si está activa o inactiva."""
        p = self.p

        def crear(parent, ave, w, h):
            sub = self.t("active") if ave["estado"] == ESTADO_ACTIVA else self.t("inactive")
            return self.tarjeta_ave(parent, ave, w, h, lambda a=ave: self.ir("admin_edit", a), sub=sub)

        extra, _ = self._pagina_con_grilla(AVES, crear, self.t("admin_birds").upper(),
                                           self.t("detection_help"))
        fila = tk.Frame(extra, bg=p["BG"])
        fila.pack(fill="x", pady=(14, 0))
        self.boton(fila, self.t("detection"), lambda: self.ir("admin_avanzada"), "primario",
                   tam=10).pack(side="left")
        self.boton(fila, self.t("exit_admin"), lambda: self.ir("config"), "suave",
                   tam=10).pack(side="left", padx=8)

    # =================================================================
    # Configuración de detección
    # =================================================================
    def vista_admin_avanzada(self):
        """Configuración avanzada de detección: solo para el personal."""
        caja = self.caja_config("⚙  " + self.t("detection"))
        tk.Label(caja, text=self.t("detection_help"), bg=self.p["SURFACE"], fg=self.p["MUTED"],
                 font=self.f(10)).pack(anchor="w")
        # Umbral de confianza (deslizador de 0.30 a 0.95 con el valor a la derecha)
        self.etiqueta(caja, self.t("conf"))
        fila = tk.Frame(caja, bg=self.p["SURFACE"])
        fila.pack(fill="x")
        lbl = tk.Label(fila, text=f"{self.v_umbral.get():.2f}", bg=self.p["SURFACE"],
                       fg=self.p["TEXT"], font=self.f(11, True), width=5)
        lbl.pack(side="right")
        ttk.Scale(fila, from_=0.3, to=0.95, variable=self.v_umbral,
                  command=lambda v: lbl.configure(text=f"{float(v):.2f}")).pack(side="left", fill="x", expand=True)
        self.etiqueta(caja, self.t("cam_url"))
        ttk.Entry(caja, textvariable=self.v_url).pack(fill="x")
        self.etiqueta(caja, self.t("reg_interval"))
        ttk.Spinbox(caja, from_=1, to=120, textvariable=self.v_intervalo, width=6).pack(anchor="w")
        self.boton(caja, self.t("apply"), self.aplicar_avanzada, "primario",
                   tam=11).pack(anchor="e", pady=(18, 0))
        self.boton(caja, self.t("back"), lambda: self.ir("admin_aves"), "suave",
                   tam=10).pack(anchor="w", pady=(0, 0))

    def aplicar_avanzada(self):
        """Pasa los valores del formulario al motor de detección."""
        self.umbral = round(self.v_umbral.get(), 2)
        self.url_camara = self.v_url.get().strip() or URL_CAMARA
        try:
            self.intervalo_registro = max(1, int(self.v_intervalo.get()))
        except (tk.TclError, ValueError):
            pass                                    # número inválido: se deja el valor anterior
        # El motor aplica los cambios en caliente (si cambia la URL se reconecta solo).
        self.motor.configurar(url=self.url_camara, umbral=self.umbral, espera=self.intervalo_registro)
        self.toast_msg("✔ " + self.t("applied"), 2500)

    # =================================================================
    # Edición de un ave
    # =================================================================
    @staticmethod
    def _copiar_recurso(ruta, carpeta):
        """Si el personal eligió un archivo de otra carpeta, lo copia a Style/Image o
        Style/Sound y devuelve solo su nombre (así la ruta sirve en cualquier PC)."""
        ruta = (ruta or "").strip()
        if not ruta or not os.path.isabs(ruta):
            return ruta
        if os.path.normcase(os.path.dirname(os.path.abspath(ruta))) == os.path.normcase(carpeta):
            return os.path.basename(ruta)
        nombre = os.path.basename(ruta)
        base, ext = os.path.splitext(nombre)
        destino, n = os.path.join(carpeta, nombre), 2
        while os.path.exists(destino) and not filecmp.cmp(ruta, destino, shallow=False):
            nombre = f"{base}_{n}{ext}"            # no pisar un archivo distinto con el mismo nombre
            destino, n = os.path.join(carpeta, nombre), n + 1
        if not os.path.exists(destino):
            os.makedirs(carpeta, exist_ok=True)
            shutil.copy2(ruta, destino)
        return nombre

    def _puede_salir(self):
        """Si hay una edición sin guardar en el panel, pregunta antes de perderla."""
        cambiado = getattr(self, "_form_cambiado", None)
        if cambiado and cambiado():
            if not messagebox.askyesno(self.t("editing"), self.t("discard_edit"), parent=self.app):
                return False
        self._form_cambiado = None
        return True

    def vista_admin_edit(self):
        """Edición de un ave en los dos idiomas. Guarda de verdad en PostgreSQL
        (tabla ave_texto + ave) y solo dice "guardado" si la base lo confirmó."""
        p, ave = self.p, self.ave_actual
        cont = self._scroll()
        c = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=20)
        c.pack(fill="both", expand=True)
        c.columnconfigure(1, weight=1)
        self.boton(c, self.t("back"), lambda: self.ir("admin_aves"), "suave",
                   tam=10).grid(row=0, column=0, sticky="w")
        tk.Label(c, text=f"{self.t('editing')} {ave['nombre']}", bg=p["BG"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).grid(row=0, column=1, sticky="w", pady=(0, 12), padx=(20, 0))

        # ---- izquierda: vista previa, botón Editar/Guardar, estado, imagen y audio ----
        izq = tk.Frame(c, bg=p["BG"])
        izq.grid(row=1, column=0, sticky="n")
        prev = tk.Frame(izq, bg=p["PLACEHOLDER"], highlightthickness=1, highlightbackground=p["BORDER"],
                        width=280, height=200)
        prev.pack(anchor="w")
        prev.pack_propagate(False)
        foto = self.foto(ave["imagen"], 270, 190)
        if foto:
            lbl = tk.Label(prev, image=foto, bg=p["PLACEHOLDER"])
            lbl.image = foto
            lbl.pack(expand=True)
        else:
            tk.Label(prev, text="🖼", bg=p["PLACEHOLDER"], fg=p["MUTED"], font=self.f(36)).pack(expand=True)
        btn = self.boton(izq, self.t("edit"), None, "primario")
        btn.pack(pady=(16, 6), fill="x")
        b_restablecer = self.boton(izq, self.t("restore"), None, "suave", tam=10)
        b_restablecer.pack(pady=(0, 10), fill="x")

        def titulo(parent, clave):
            tk.Label(parent, text=self.t(clave), bg=p["BG"], fg=p["TEXT"],
                     font=self.f(10, True)).pack(anchor="w", pady=(8, 2))

        v_estado = tk.StringVar(value=self.t("active" if ave["estado"] == ESTADO_ACTIVA else "inactive"))
        v_imagen = tk.StringVar(value=ave["imagen"])
        v_audio = tk.StringVar(value=ave["audio"])
        titulo(izq, "status")
        cb_estado = ttk.Combobox(izq, textvariable=v_estado, state="readonly",
                                 values=[self.t("active"), self.t("inactive")])
        cb_estado.pack(fill="x")

        def examinar(var, tipos):
            ruta = filedialog.askopenfilename(filetypes=tipos)
            if ruta:
                var.set(ruta)

        archivos = []
        for clave, var, tipos in (("image", v_imagen, [("Images", "*.png *.jpg *.jpeg *.gif *.webp")]),
                                  ("audio", v_audio, [("Audio", "*.wav *.mp3 *.ogg")])):
            titulo(izq, clave)
            fila = tk.Frame(izq, bg=p["BG"])
            fila.pack(fill="x")
            e = ttk.Entry(fila, textvariable=var, width=22)
            e.pack(side="left", fill="x", expand=True)
            b = self.boton(fila, self.t("choose"), lambda v=var, t=tipos: examinar(v, t), "suave",
                           tam=9, padx=10, pady=6)
            b.pack(side="left", padx=(6, 0))
            archivos.append((e, b))

        # ---- derecha: los textos en español e inglés, lado a lado ----
        der = tk.Frame(c, bg=p["BG"])
        der.grid(row=1, column=1, sticky="new", padx=(20, 0))
        der.columnconfigure(1, weight=1, uniform="idioma")
        der.columnconfigure(2, weight=1, uniform="idioma")
        tk.Label(der, text=self.t("lang_es"), bg=p["BG"], fg=p["TEXT"],
                 font=self.f(12, True)).grid(row=0, column=1, sticky="w", padx=(0, 8))
        cab_en = tk.Frame(der, bg=p["BG"])
        cab_en.grid(row=0, column=2, sticky="ew", padx=(8, 0))
        tk.Label(cab_en, text=self.t("lang_en"), bg=p["BG"], fg=p["TEXT"],
                 font=self.f(12, True)).pack(side="left")
        hay_traductor = Traductor.disponible("es", "en")
        b_traducir = self.boton(cab_en, self.t("translate") if hay_traductor else self.t("no_translator"),
                                None, "cta", tam=9, padx=10, pady=5)
        b_traducir.pack(side="right")
        nota = tk.Label(der, text="", bg=p["BG"], fg=p["CTA"], font=self.f(9, True),
                        wraplength=320, justify="left")
        nota.grid(row=1, column=2, sticky="w", padx=(8, 0), pady=(4, 0))
        if ave["textos"]["en"].get("traducido"):
            nota.configure(text=self.t("auto_note"))

        # (clave del texto, campo del ave, alto): alto 0 = una línea (Entry), si no = Text de N líneas
        campos = (("name", "nombre", 0), ("description", "descripcion", 7), ("fun_fact", "dato", 4),
                  ("habitat", "habitat", 0), ("diet", "dieta", 0))
        # widgets["es"]["descripcion"] -> el cuadro de la descripción en español
        widgets = {"es": {}, "en": {}}
        for i, (clave, campo, alto) in enumerate(campos, start=2):
            tk.Label(der, text=self.t(clave), bg=p["BG"], fg=p["TEXT"], font=self.f(10, True)
                     ).grid(row=i, column=0, sticky="nw", pady=8, padx=(0, 12))
            for col, lang in ((1, "es"), (2, "en")):
                if alto:
                    w = tk.Text(der, height=alto, width=10, wrap="word", font=self.f(10), bg=p["SURFACE"],
                                fg=p["TEXT"], insertbackground=p["TEXT"], relief="solid", borderwidth=1)
                    w.insert("1.0", ave["textos"][lang][campo])
                else:
                    w = ttk.Entry(der, width=10)
                    w.insert(0, ave["textos"][lang][campo])
                w.grid(row=i, column=col, sticky="ew", pady=8, padx=(0, 8) if col == 1 else (8, 0))
                widgets[lang][campo] = w

        # ---- utilidades del formulario ----
        def leer(w):                                # texto de un Entry o de un Text
            return (w.get("1.0", "end") if isinstance(w, tk.Text) else w.get()).strip()

        def escribir(w, valor):                     # reemplaza el contenido de un Entry o Text
            if isinstance(w, tk.Text):
                w.delete("1.0", "end")
                w.insert("1.0", valor)
            else:
                w.delete(0, "end")
                w.insert(0, valor)

        def leer_todo():                            # foto completa del formulario (para comparar)
            datos = {lang: {c: leer(w) for c, w in ws.items()} for lang, ws in widgets.items()}
            datos["extra"] = (v_estado.get(), v_imagen.get().strip(), v_audio.get().strip())
            return datos

        # Se recuerda cómo estaba al abrir: sirve para saber si hay cambios sin guardar
        # (self._form_cambiado lo usa _puede_salir) y qué campos cambió el personal
        original = leer_todo()
        auto = {}                     # última traducción automática (para saber si se revisó)
        self._form_cambiado = lambda: leer_todo() != original

        def editable(si):                           # modo lectura / modo edición
            for ws in widgets.values():
                for w in ws.values():
                    w.configure(state="normal" if si else ("disabled" if isinstance(w, tk.Text) else "readonly"))
            cb_estado.configure(state="readonly" if si else "disabled")
            for e, b in archivos:
                e.configure(state="normal" if si else "readonly")
                b.configure(state="normal" if si else "disabled")
            b_traducir.configure(state="normal" if si and hay_traductor else "disabled")

        def con_vida(funcion):
            """Ejecuta `funcion` en el hilo de la interfaz, si la vista sigue abierta."""
            def envoltura(*a):
                try:
                    if btn.winfo_exists():
                        funcion(*a)
                except tk.TclError:
                    pass
            return lambda *a: self.en_interfaz(lambda: envoltura(*a))

        def siempre(funcion):
            """Como con_vida, pero `funcion` se ejecuta SIEMPRE: los datos en memoria se
            actualizan aunque el personal ya haya salido de esta pantalla. El primer argumento
            (`vivo`) dice si la pantalla sigue abierta, para tocar sus botones solo en ese caso."""
            def envoltura(*a):
                try:
                    vivo = bool(btn.winfo_exists())
                except tk.TclError:
                    vivo = False
                funcion(vivo, *a)
            return lambda *a: self.en_interfaz(lambda: envoltura(*a))

        # ---- traducir (Argos, en un hilo aparte: la primera vez tarda unos segundos) ----
        def traducir():
            # Solo se traduce lo que cambió en español (o lo que está vacío en inglés): así una
            # traducción automática nunca reemplaza un texto en inglés que ya estaba bien.
            es = {c: leer(w) for c, w in widgets["es"].items()
                  if leer(w) != original["es"][c] or not leer(widgets["en"][c])}
            if not es:
                self.toast_msg("ℹ " + self.t("nothing_translate"), 4000)
                return
            b_traducir.configure(text=self.t("translating"), state="disabled")

            @con_vida
            def listo(resultado, error):
                b_traducir.configure(text=self.t("translate"), state="normal")
                if error:
                    self.toast_msg(f"✖ {error}", 6000)
                    return
                for campo, texto in resultado.items():
                    escribir(widgets["en"][campo], texto)
                    auto[campo] = texto
                nota.configure(text=self.t("auto_note"))

            def trabajo():
                try:
                    listo({c: Traductor.traducir(v, "es", "en") for c, v in es.items() if v}, None)
                except Exception as error:
                    listo({}, error)

            threading.Thread(target=trabajo, daemon=True).start()

        # ---- guardar en PostgreSQL (en un hilo aparte) ----
        def guardar():
            datos = leer_todo()
            if not datos["es"]["nombre"]:
                self.toast_msg("✖ " + self.t("required_name"), 4000)
                return
            en_cambiado = datos["en"] != original["en"]
            if auto:     # sigue marcada como automática si nadie retocó lo que tradujo Argos
                traducido = all(leer(widgets["en"][c]) == t for c, t in auto.items())
            else:
                traducido = bool(ave["textos"]["en"].get("traducido")) and not en_cambiado
            textos = {"es": dict(datos["es"], traducido=False), "en": dict(datos["en"], traducido=traducido)}
            estado, imagen, audio = datos["extra"]
            activa = estado == self.t("active")
            editable(False)
            btn.configure(text=self.t("saving"), state="disabled")

            @siempre
            def listo(vivo, resultado, error):
                if error:
                    print(f"[ERROR] Al guardar el ave {ave['id']}: {error}")
                    self.toast_msg(f"✖ {self.t('save_error')}: {error}", 7000)
                    if vivo:                        # se puede volver a intentar
                        btn.configure(text=self.t("save"), state="normal")
                        editable(True)
                    return
                # 1) Datos en memoria (siempre, aunque ya no se esté en esta pantalla)
                img, aud = resultado
                for lang in Textos.IDIOMAS:
                    ave["textos"][lang].update(textos[lang], editado=True)
                ave["estado"] = ESTADO_ACTIVA if activa else "inactiva"
                ave["imagen"], ave["audio"] = img, aud
                aplicar_textos(ave, self.lang)
                AVES.sort(key=lambda a: a["nombre"])
                self._version_local += 1             # invalida recargas en curso
                self._imgs.clear()
                # 2) Pantalla (solo si sigue abierta)
                self.toast_msg("✔ " + self.t("saved"), 2500)
                if vivo:
                    self._form_cambiado = None
                    self.construir()

            def trabajo():
                try:
                    img = self._copiar_recurso(imagen, CARPETA_IMAGENES)
                    aud = self._copiar_recurso(audio, CARPETA_SONIDOS)
                    Textos.guardar_ave(ave["id"], textos, img, aud, activa)
                    # Pre-generar audios de voz de la ficha si cambió el texto
                    narrador = getattr(self, "narrador", None)
                    if narrador and getattr(narrador, "disponible", False):
                        for lang in ("es", "en"):
                            t_info = textos.get(lang, {})
                            n = t_info.get("nombre") or ave["textos"][lang].get("nombre", "")
                            d = t_info.get("descripcion") or ave["textos"][lang].get("descripcion", "")
                            f = t_info.get("dato") or ave["textos"][lang].get("dato", "")
                            lbl = "Dato curioso:" if lang == "es" else "Fun fact:"
                            texto_ficha = f"{n}. {d} {lbl} {f}".strip()
                            ruta_v = obtener_ruta_audio_voz(texto_ficha, lang)
                            if ruta_v and not os.path.isfile(ruta_v):
                                narrador._cola.put((0, texto_ficha, lang, ruta_v))
                    listo((img, aud), None)
                except Exception as error:
                    listo(None, error)

            threading.Thread(target=trabajo, daemon=True).start()

        # ---- restablecer a lo predeterminado (Catalogo.py + imagen y sonido originales) ----
        info = Catalogo.info(ave["id"], "es") or {}
        imagen_orig = info.get("image") or ave["imagen"]
        audio_orig = info.get("sound") or ave["audio"]

        def restablecer():
            editado = any(ave["textos"][lang].get("editado") for lang in Textos.IDIOMAS)
            if (not editado and ave["estado"] == ESTADO_ACTIVA and ave["imagen"] == imagen_orig
                    and ave["audio"] == audio_orig and not self._form_cambiado()):
                self.toast_msg("ℹ " + self.t("nothing_restore"), 3500)
                return
            if not messagebox.askyesno(self.t("restore").strip("↺ "),
                                       self.t("restore_confirm").format(n=ave["nombre"]),
                                       icon="warning", parent=self.app):
                return
            editable(False)
            btn.configure(state="disabled")
            b_restablecer.configure(text=self.t("saving"), state="disabled")
            lang = self.lang

            @siempre
            def listo(vivo, nuevo, error):
                if error:
                    print(f"[ERROR] Al restablecer el ave {ave['id']}: {error}")
                    self.toast_msg(f"✖ {self.t('restore_error')}: {error}", 7000)
                    if vivo:
                        b_restablecer.configure(text=self.t("restore"), state="normal")
                        btn.configure(state="normal")
                    return
                # 1) Datos en memoria (siempre)
                reemplazar_catalogo(nuevo)          # `ave` es el mismo objeto, ya actualizado
                if lang != self.lang:
                    aplicar_idioma_catalogo(self.lang)
                self._version_local += 1             # invalida recargas en curso
                self._imgs.clear()
                # 2) Pantalla (solo si sigue abierta)
                self.toast_msg("✔ " + self.t("restored"), 3000)
                if vivo:
                    self._form_cambiado = None
                    self.construir()

            def trabajo():
                try:
                    Textos.restablecer_ave(ave["id"], imagen_orig, audio_orig)
                    listo(cargar_catalogo(lang), None)     # se vuelve a leer todo desde la base
                except Exception as error:
                    listo(None, error)

            threading.Thread(target=trabajo, daemon=True).start()

        def alternar():
            if str(cb_estado.cget("state")) == "disabled":
                editable(True)
                btn.configure(text=self.t("save"), bg=p["OK"], fg=p["ON_OK"])
            else:
                guardar()

        btn.configure(command=alternar)
        b_traducir.configure(command=traducir)
        b_restablecer.configure(command=restablecer)
        editable(False)
