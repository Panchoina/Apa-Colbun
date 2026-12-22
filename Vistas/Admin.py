# =====================================================================
# Vistas/Admin.py — panel del personal.
#
# Contiene, por secciones:
#   Acceso       pantalla de usuario y contraseña (se validan contra la tabla usuario de
#                PostgreSQL; ver Negocio/Usuarios.py)
#   Lista        todas las aves (activas e inactivas) para elegir cuál editar
#   Servidor     IP del PC servidor (base de datos y video en vivo) y la detección que
#                corre allá: IP de la cámara, umbral y votos (se mandan directo al
#                servidor, que los aplica al instante; ver Negocio/ConfigDeteccion.py)
#   Edición      textos en español e inglés, traducción automática, guardar y restablecer
#
# Todo lo que toca la base de datos o el traductor corre en un hilo aparte; el
# resultado vuelve a la interfaz con self.en_interfaz() (ver Interfaz.py).
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import filecmp
import json
import os
import shutil
import threading
import tkinter as tk
import urllib.request
from tkinter import filedialog, messagebox

import ttkbootstrap as ttk

import Idiomas
from Componentes import Kiosco
from Componentes.TecladoPantalla import TecladoPantalla
from Componentes.Widgets import BarraDesplazamiento
from Config import CARPETA_IMAGENES, CARPETA_SONIDOS, MODO_KIOSCO
from Negocio import Ajustes, Catalogo, Conservacion, ConfigDeteccion, Database, Historial, Textos, Traductor, Usuarios
from Negocio.Aves import (AVES, ESTADO_ACTIVA, aplicar_textos, aplicar_idioma_catalogo,
                          cargar_catalogo, reemplazar_catalogo)


class VistaAdmin:
    """Panel del personal. Se entra desde Configuración → Zona del personal."""

    # =================================================================
    # Marco del panel: encabezado gris grafito, aviso y barra lateral
    # =================================================================
    # El panel se ve claramente distinto de la app del visitante (que es azul), para
    # que el personal siempre sepa que está en modo administrador.
    def header_admin(self):
        """Encabezado del panel: título, distintivo naranja "MODO ADMINISTRADOR", logo y
        botón para volver a la app. Debajo, una franja naranja y un aviso."""
        p = self.p
        h = tk.Frame(self.root, bg=p["ADM_NAV"], padx=20, pady=12)
        h.pack(fill="x")
        candado = tk.Label(h, text="🔒", bg=p["ADM_ACENTO"], fg="#FFFFFF", font=self.f(15, True), width=3)
        candado.pack(side="left", ipady=4)
        titulos = tk.Frame(h, bg=p["ADM_NAV"])
        titulos.pack(side="left", padx=(12, 14))
        tk.Label(titulos, text=self.t("admin_header"), bg=p["ADM_NAV"], fg=p["ADM_TXT"],
                 font=self.f(15, titulo=True)).pack(anchor="w")
        tk.Label(titulos, text=self.t("admin_header_sub"), bg=p["ADM_NAV"], fg=p["ADM_SUB"],
                 font=self.f(9, True)).pack(anchor="w")
        self.pildora(h, self.t("admin_badge"), lambda: None, p["ADM_ACENTO"], "#FFFFFF", p["ADM_NAV"],
                     tam=9, padx=12, pady=5).pack(side="left")

        logo = self._cargar_logo()
        if logo:
            etiqueta = tk.Label(h, image=logo, bg=p["ADM_NAV"])
            etiqueta.image = logo
            etiqueta.pack(side="right", padx=(16, 0))
        self.pildora(h, self.t("admin_back_app"), lambda: self.ir("inicio"), p["ADM_NAV"], p["ADM_TXT"],
                     p["ADM_NAV"], tam=10, padx=14, pady=7, borde=p["ADM_SUB"]).pack(side="right")

        # Franja naranja + aviso: "solo personal autorizado"
        tk.Frame(self.root, bg=p["ADM_ACENTO"], height=4).pack(fill="x")
        tk.Label(self.root, text=self.t("admin_notice"), bg=p["ADM_AVISO"], fg=p["ADM_AVISO_TXT"],
                 font=self.f(10, True), anchor="w", padx=22, pady=6).pack(fill="x")

    def _marco_admin(self, activo):
        """Barra lateral a la izquierda (secciones del panel) y, a la derecha, el área de
        contenido que se devuelve. `activo`: "aves" o "deteccion"."""
        p = self.p
        lateral = tk.Frame(self.contenido, bg=p["ADM_SIDE"], width=232)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        tk.Frame(lateral, bg=p["ADM_SIDE"], height=18).pack()

        def opcion(texto, clave, destino):
            elegido = clave == activo
            fondo = p["ADM_SIDE_ACT"] if elegido else p["ADM_SIDE"]
            fila = tk.Frame(lateral, bg=fondo, cursor="hand2")
            fila.pack(fill="x", pady=1)
            tk.Frame(fila, bg=p["ADM_ACENTO"] if elegido else fondo, width=4).pack(side="left", fill="y")
            etiqueta = tk.Label(fila, text=texto, bg=fondo, fg=p["ADM_TXT"] if elegido else p["ADM_SUB"],
                                font=self.f(11, True), anchor="w", padx=16, pady=12, cursor="hand2")
            etiqueta.pack(side="left", fill="x", expand=True)
            for w in (fila, etiqueta):
                w.bind("<Button-1>", lambda e: self.ir(destino))
                if not elegido:                     # efecto al pasar el mouse
                    w.bind("<Enter>", lambda e: (fila.configure(bg=p["ADM_SIDE_ACT"]),
                                                 etiqueta.configure(bg=p["ADM_SIDE_ACT"])))
                    w.bind("<Leave>", lambda e: (fila.configure(bg=fondo), etiqueta.configure(bg=fondo)))
            etiqueta._voz = self._limpiar_voz(texto)

        opcion(self.t("admin_menu_birds"), "aves", "admin_aves")
        opcion(self.t("admin_menu_detection"), "deteccion", "admin_avanzada")
        # Abajo: quién inició sesión
        pie = tk.Frame(lateral, bg=p["ADM_SIDE"], padx=18, pady=16)
        pie.pack(side="bottom", fill="x")
        self.boton(pie, self.t("admin_close_app"), self.confirmar_cierre, "suave", tam=10, padx=10, pady=7
                   ).pack(side="bottom", fill="x", pady=(14, 0))
        tk.Label(pie, text=self.t("admin_session"), bg=p["ADM_SIDE"], fg=p["ADM_SUB"],
                 font=self.f(9)).pack(anchor="w")
        tk.Label(pie, text=f"👤  {self.usuario['nombre']}", bg=p["ADM_SIDE"], fg=p["ADM_TXT"],
                 font=self.f(11, True)).pack(anchor="w")

        area = tk.Frame(self.contenido, bg=p["BG"])
        area.pack(side="left", fill="both", expand=True)
        return area

    def confirmar_cierre(self):
        """Cierra la app desde el panel (en modo kiosco es la única forma de cerrarla)."""
        if self.vista == "admin_edit" and not self._puede_salir():
            return
        if messagebox.askyesno(self.t("admin_close_title"), self.t("admin_close_ask"), parent=self.app):
            self.cerrar_app()

    def _titulo_admin(self, parent, titulo, subtitulo=None, migas=None):
        """Título de una página del panel, con "migas de pan" opcionales
        (por ejemplo: Aves registradas › Cisne de cuello negro)."""
        p = self.p
        if migas:
            fila = tk.Frame(parent, bg=p["BG"])
            fila.pack(anchor="w", pady=(0, 4))
            for i, (texto, destino) in enumerate(migas):
                if i:
                    tk.Label(fila, text="›", bg=p["BG"], fg=p["MUTED"], font=self.f(10)).pack(side="left", padx=6)
                l = tk.Label(fila, text=texto, bg=p["BG"], fg=p["ACCENT"] if destino else p["MUTED"],
                             font=self.f(10, True), cursor="hand2" if destino else "")
                l.pack(side="left")
                if destino:
                    l.bind("<Button-1>", lambda e, d=destino: self.ir(d))
        tk.Label(parent, text=titulo, bg=p["BG"], fg=p["TITULO"], font=self.f(22, titulo=True)).pack(anchor="w")
        if subtitulo:
            tk.Label(parent, text=subtitulo, bg=p["BG"], fg=p["MUTED"], font=self.f(10)).pack(anchor="w", pady=(2, 0))

    # =================================================================
    # Acceso
    # =================================================================
    def vista_admin_login(self):
        """Tarjeta de acceso centrada, con el mismo encabezado gris del panel."""
        p = self.p
        caja = tk.Frame(self.contenido, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=44, pady=30)
        caja.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(caja, text="🔒", bg=p["ADM_ACENTO"], fg="#FFFFFF", font=self.f(20, True), width=3
                 ).pack(pady=(0, 12), ipady=6)
        tk.Label(caja, text=self.t("admin_title"), bg=p["SURFACE"], fg=p["TITULO"],
                 font=self.f(18, titulo=True)).pack()
        tk.Label(caja, text=self.t("admin_login_note"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10), wraplength=300, justify="center").pack(pady=(4, 18))
        tk.Label(caja, text=self.t("user"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10, True)).pack(anchor="w")
        e_user = ttk.Entry(caja, width=32)
        e_user.pack(pady=(2, 10))
        tk.Label(caja, text=self.t("password"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10, True)).pack(anchor="w")
        e_pass = ttk.Entry(caja, width=32, show="•")       # la contraseña no se ve al escribir
        e_pass.pack(pady=(2, 18))

        def ingresar(_=None):
            # La consulta y bcrypt corren en un hilo: la pantalla no se congela si la base no responde
            if str(b_ingresar.cget("state")) == "disabled":
                return                                      # ya se está verificando
            nombre, clave = e_user.get(), e_pass.get()
            if not nombre.strip() or not clave:
                self.toast_msg("✖ " + self.t("login_error"), 3000)
                return
            b_ingresar.configure(text=self.t("login_checking"), state="disabled")

            def trabajo():
                usuario, error = None, "login_error"        # texto que se muestra si no ingresa
                try:
                    usuario = Usuarios.verificar(nombre, clave)
                except Usuarios.SinTabla as e:
                    print(f"[ERROR] {e}")
                    error = "login_no_table"
                except Exception as e:
                    print(f"[ERROR] No se pudo verificar el usuario: {e}")
                    error = "login_no_db"
                self.en_interfaz(lambda: mostrar(usuario, error))

            threading.Thread(target=trabajo, daemon=True).start()

        def mostrar(usuario, error):
            try:
                if not b_ingresar.winfo_exists():
                    return                                  # se salió de esta pantalla: no se ingresa
            except tk.TclError:
                return
            if usuario:
                self.admin, self.usuario = True, usuario
                self.ir("admin_aves")
                return
            b_ingresar.configure(text=self.t("login"), state="normal")
            e_pass.delete(0, "end")
            self.toast_msg("✖ " + self.t(error), 3000 if error == "login_error" else 7000)

        b_ingresar = self.boton(caja, self.t("login"), ingresar, "primario")
        b_ingresar.pack(fill="x")
        e_pass.bind("<Return>", ingresar)                   # Enter también ingresa
        e_user.bind("<Return>", ingresar)
        e_user.focus_set()
        if MODO_KIOSCO:                                     # equipo táctil: teclado dibujado por la app
            caja.place_configure(rely=0.02, anchor="n")
            TecladoPantalla(self.contenido, (e_user, e_pass), ingresar, p, self.f(13, True)
                            ).place(relx=0.5, rely=0.99, anchor="s")

    # =================================================================
    # Teclado en pantalla del panel (solo en modo kiosco)
    # =================================================================
    def _tocar_campo(self, e):
        """Al tocar un campo donde se puede escribir aparece el teclado; al tocar otra cosa
        se oculta (salvo el propio teclado y la barra de desplazamiento)."""
        if not self.vista.startswith("admin") or self.vista == "admin_login":
            return                                          # el acceso tiene su propio teclado
        w, teclado = e.widget, getattr(self, "_teclado", None)
        try:
            if not isinstance(w, tk.Misc) or not w.winfo_exists():
                return                                      # lista desplegable, o la pantalla ya cambió
            if teclado is not None and not teclado.winfo_exists():
                teclado = self._teclado = None              # era de la pantalla anterior
            if w.winfo_class() in ("TEntry", "TSpinbox", "Text"):
                if str(w.cget("state")) == "normal":
                    self._mostrar_teclado(w)
                    return
            elif isinstance(w, BarraDesplazamiento) or (teclado and str(w).startswith(str(teclado))):
                return
            if teclado:
                self._ocultar_teclado()
        except tk.TclError:
            pass

    def _mostrar_teclado(self, campo):
        """Pone el teclado abajo. No tapa nada: el contenido se achica y se desplaza hasta
        que el campo quede a la vista."""
        teclado = getattr(self, "_teclado", None)
        if teclado is None:
            # Letra de tamaño fijo: con texto grande el teclado no dejaría espacio para el campo
            fuente = (self.fuentes["texto"], 13, "bold")
            teclado = self._teclado = TecladoPantalla(self.root, (campo,), None, self.p, fuente,
                                                      al_ocultar=self._ocultar_teclado)
            teclado.pack(side="bottom", fill="x", before=self.contenido)
        teclado.campo = campo
        self.app.update_idletasks()
        d = self._desplazable
        if d is not None and d.winfo_exists():
            arriba = campo.winfo_rooty() - d.interior.winfo_rooty()
            abajo = arriba + campo.winfo_height()
            vista = d.medidas()[1]
            if arriba < d.y or abajo > d.y + vista:
                d.destino = None                            # detiene la animación de la rueda
                d.mover_a(arriba - 12 if arriba < d.y else min(arriba - 12, abajo + 12 - vista))

    def _ocultar_teclado(self):
        if getattr(self, "_teclado", None) is not None:
            self._teclado.destroy()
            self._teclado = None

    # =================================================================
    # Lista de aves (tabla)
    # =================================================================
    def vista_admin_aves(self):
        """Tabla con todas las aves (activas e inactivas): foto, nombre, estado, si sus
        textos fueron editados y el botón Editar. Distinta a propósito de las tarjetas
        que ve el visitante."""
        p = self.p
        area = self._marco_admin("aves")
        cont = self._scroll(area)
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=22)
        pagina.pack(fill="both", expand=True)
        self._titulo_admin(pagina, self.t("admin_birds"), self.t("admin_birds_sub").format(n=len(AVES)))

        tabla = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"])
        tabla.pack(fill="x", pady=(18, 0))
        anchos = (86, 0, 150, 150, 120)                    # columnas: foto, ave, estado, textos, botón

        def columnas(fila):
            for i, ancho in enumerate(anchos):
                fila.columnconfigure(i, minsize=ancho, weight=1 if ancho == 0 else 0)

        encabezado = tk.Frame(tabla, bg=p["HOVER"], padx=12, pady=8)
        encabezado.pack(fill="x")
        columnas(encabezado)
        for col, texto in ((1, self.t("col_bird")), (2, self.t("col_status")), (3, self.t("col_texts"))):
            tk.Label(encabezado, text=texto, bg=p["HOVER"], fg=p["MUTED"], font=self.f(9, True)
                     ).grid(row=0, column=col, sticky="w")

        for k, ave in enumerate(AVES):
            if k:
                tk.Frame(tabla, bg=p["BORDER"], height=1).pack(fill="x")
            fila = tk.Frame(tabla, bg=p["SURFACE"], padx=12, pady=8)
            fila.pack(fill="x")
            columnas(fila)
            foto = self.foto(ave["imagen"], 72, 52)
            miniatura = tk.Label(fila, image=foto, bg=p["SURFACE"]) if foto else tk.Label(
                fila, text="🖼", bg=p["PLACEHOLDER"], width=8, height=3)
            miniatura.image = foto
            miniatura.grid(row=0, column=0, sticky="w")
            nombres = tk.Frame(fila, bg=p["SURFACE"])
            nombres.grid(row=0, column=1, sticky="w")
            tk.Label(nombres, text=ave["nombre"], bg=p["SURFACE"], fg=p["TITULO"],
                     font=self.f(12, True)).pack(anchor="w")
            tk.Label(nombres, text=ave["cientifico"], bg=p["SURFACE"], fg=p["MUTED"],
                     font=self.f(9, italic=True)).pack(anchor="w")
            activa = ave["estado"] == ESTADO_ACTIVA
            tk.Label(fila, text=("●  " + self.t("active")) if activa else ("○  " + self.t("inactive")),
                     bg=p["OK"] if activa else p["PLACEHOLDER"], fg=p["ON_OK"] if activa else p["MUTED"],
                     font=self.f(9, True), padx=10, pady=3).grid(row=0, column=2, sticky="w")
            editado = any(ave["textos"][lang].get("editado") for lang in Textos.IDIOMAS)
            tk.Label(fila, text=("✎  " + self.t("texts_edited")) if editado else self.t("texts_original"),
                     bg=p["SURFACE"], fg=p["ADM_ACENTO"] if editado else p["MUTED"],
                     font=self.f(10, True)).grid(row=0, column=3, sticky="w")
            self.boton(fila, self.t("edit_btn"), lambda a=ave: self.ir("admin_edit", a), "primario",
                       tam=10, padx=14, pady=6).grid(row=0, column=4, sticky="e")

    # =================================================================
    # Conexión con el servidor
    # =================================================================
    def vista_admin_avanzada(self):
        """Solo para el personal: IP del PC servidor (base de datos y video en vivo) y,
        más abajo, la detección que corre en el servidor (cámara, umbral y votos)."""
        p = self.p
        area = self._marco_admin("deteccion")
        cont = self._scroll(area)
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=22)
        pagina.pack(fill="both", expand=True)
        self._titulo_admin(pagina, self.t("server_and_det"), self.t("detection_help"))
        caja = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"],
                        padx=28, pady=22)
        caja.pack(fill="x", pady=(18, 0))
        tk.Label(caja, text="🖧  " + self.t("server_conn"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(anchor="w", pady=(0, 6))

        self.etiqueta(caja, self.t("server_ip"))
        self.v_ip = tk.StringVar(value=Ajustes.ip_servidor())
        entrada = ttk.Entry(caja, textvariable=self.v_ip, width=28, font=self.f(12))
        entrada.pack(anchor="w")
        entrada.bind("<Return>", lambda e: self.guardar_ip_servidor())
        tk.Label(caja, text=self.t("server_ip_help"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(10), wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))

        # Resultado de "Probar conexión"
        self.lbl_prueba = tk.Label(caja, text="", bg=p["SURFACE"], fg=p["TEXT"],
                                   font=self.f(11), wraplength=560, justify="left")
        self.lbl_prueba.pack(anchor="w", pady=(12, 0))

        fila = tk.Frame(caja, bg=p["SURFACE"])
        fila.pack(fill="x", pady=(16, 0))
        self.boton(fila, self.t("server_save"), self.guardar_ip_servidor, "primario",
                   tam=11).pack(side="right")
        self.boton(fila, self.t("server_test"), self.probar_servidor, "suave",
                   tam=11).pack(side="right", padx=8)

        if MODO_KIOSCO:
            self._caja_pantallas(pagina)
        self._caja_deteccion(pagina)
        entrada.focus_set()

    # ---------- Pantallas del equipo táctil (solo en modo kiosco) ----------
    def _caja_pantallas(self, pagina):
        """Cuándo se ve la cámara en la segunda pantalla y cuál es la pantalla de cada ventana.
        Se aplica al instante y queda guardado en pantallas.json."""
        p = self.p
        caja = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1, highlightbackground=p["BORDER"],
                        padx=28, pady=22)
        caja.pack(fill="x", pady=(16, 0))
        tk.Label(caja, text="🖥  " + self.t("screens_title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(anchor="w", pady=(0, 6))
        self.lbl_pantallas = tk.Label(caja, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                                      wraplength=560, justify="left")
        self.lbl_pantallas.pack(anchor="w")
        self._mostrar_n_pantallas()

        fila = tk.Frame(caja, bg=p["SURFACE"])
        fila.pack(fill="x", pady=(14, 0))
        self.v_cam_siempre = tk.BooleanVar(value=self.ajustes_pantallas["camara_siempre"])
        self.interruptor_movil(fila, self.v_cam_siempre, lambda *_: self._cambiar_pantallas(
            camara_siempre=self.v_cam_siempre.get()), p["SURFACE"]).pack(side="left")
        tk.Label(fila, text=self.t("screens_always"), bg=p["SURFACE"], fg=p["TEXT"], font=self.f(11, True)
                 ).pack(side="left", padx=(12, 0))
        tk.Label(caja, text=self.t("screens_always_help"), bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                 wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))
        self.boton(caja, self.t("screens_swap"), lambda: self._cambiar_pantallas(
            intercambiar=not self.ajustes_pantallas["intercambiar"]), "suave", tam=11).pack(anchor="e", pady=(12, 0))

    def _mostrar_n_pantallas(self):
        """Cuántas pantallas ve la app (si esa sección del panel está abierta)."""
        try:
            if self.lbl_pantallas.winfo_exists():
                self.lbl_pantallas.configure(text=self.t("screens_two" if self.pantalla_camara else "screens_one"))
        except (tk.TclError, AttributeError):
            pass

    def _cambiar_pantallas(self, **cambios):
        if "intercambiar" in cambios and not self.pantalla_camara:
            self.toast_msg("ℹ " + self.t("screens_one"), 6000)
            return
        self.ajustes_pantallas.update(cambios)
        try:
            Kiosco.guardar_ajustes(self.ajustes_pantallas)
        except OSError as error:
            print(f"[ERROR] No se pudo guardar pantallas.json: {error}")
            self.toast_msg("✖ " + self.t("screens_no_save"), 6000)
        if cambios.get("camara_siempre") is False and self.camara_abierta():
            self.cerrar_camara()                            # desde ahora se abre con su botón
        self._ubicar_pantallas()

    # ---------- Detección (corre en el PC servidor) ----------
    def _caja_deteccion(self, pagina):
        p = self.p
        caja = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1,
                        highlightbackground=p["BORDER"], padx=28, pady=22)
        caja.pack(fill="x", pady=(16, 0))
        tk.Label(caja, text="🎯  " + self.t("det_title"), bg=p["SURFACE"], fg=p["TEXT"],
                 font=self.f(16, titulo=True)).pack(anchor="w", pady=(0, 6))
        tk.Label(caja, text=self.t("det_help"), bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                 wraplength=560, justify="left").pack(anchor="w")

        # IP de la cámara (+ la dirección completa que resulta)
        self._url_camara_actual = ""
        self.etiqueta(caja, self.t("det_cam_ip"))
        self.v_cam_ip = tk.StringVar()
        e_cam = ttk.Entry(caja, textvariable=self.v_cam_ip, width=28, font=self.f(12))
        e_cam.pack(anchor="w")
        lbl_url = tk.Label(caja, text="", bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                           wraplength=560, justify="left")
        lbl_url.pack(anchor="w", pady=(6, 0))

        def ver_url(*_):
            url = ConfigDeteccion.url_con_ip(self._url_camara_actual, self.v_cam_ip.get())
            lbl_url.configure(text=f"{self.t('det_cam_full')} {url}" if url else self.t("det_cam_help"))
        self.v_cam_ip.trace_add("write", ver_url)

        # Umbral de confianza (deslizador de 0.30 a 0.95 con el valor a la derecha)
        self.etiqueta(caja, self.t("conf"))
        self.v_umbral = tk.DoubleVar(value=0.70)
        fila = tk.Frame(caja, bg=p["SURFACE"])
        fila.pack(fill="x")
        lbl_umbral = tk.Label(fila, text="0.70", bg=p["SURFACE"], fg=p["TEXT"],
                              font=self.f(11, True), width=5)
        lbl_umbral.pack(side="right")
        ttk.Scale(fila, from_=0.3, to=0.95, variable=self.v_umbral,
                  command=lambda v: lbl_umbral.configure(text=f"{float(v):.2f}")).pack(
            side="left", fill="x", expand=True)
        self.v_umbral.trace_add("write", lambda *_: lbl_umbral.configure(text=f"{self.v_umbral.get():.2f}"))

        # Votos necesarios
        self.etiqueta(caja, self.t("det_votes"))
        self.v_votos = tk.IntVar(value=5)
        ttk.Spinbox(caja, from_=ConfigDeteccion.VOTOS_MIN, to=ConfigDeteccion.VOTOS_MAX,
                    textvariable=self.v_votos, width=6, font=self.f(12)).pack(anchor="w")
        tk.Label(caja, text=self.t("det_votes_help"), bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10),
                 wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))

        self.lbl_det = tk.Label(caja, text="", bg=p["SURFACE"], fg=p["MUTED"], font=self.f(11),
                                wraplength=560, justify="left")
        self.lbl_det.pack(anchor="w", pady=(12, 0))
        self.btn_det = self.boton(caja, self.t("det_save"), self.guardar_deteccion, "primario", tam=11)
        self.btn_det.pack(anchor="e", pady=(16, 0))
        self._cargar_deteccion()

    def _det_mensaje(self, clave, error=False, extra=""):
        """Mensaje bajo el formulario de detección (si la pantalla sigue abierta)."""
        try:
            if self.lbl_det.winfo_exists():
                self.lbl_det.configure(text=self.t(clave) + extra,
                                       fg=self.p["CTA"] if error else self.p["MUTED"])
                return True
        except (tk.TclError, AttributeError):
            pass
        return False

    def _cargar_deteccion(self):
        """Lee de la base la configuración que está usando el servidor (en segundo plano)."""
        self._det_listo = False
        self._det_mensaje("det_loading")

        def trabajo():
            try:
                config, error = ConfigDeteccion.leer(), None
            except Exception as e:
                config, error = None, e

            def mostrar():
                if not self._det_mensaje("det_loading"):
                    return                              # se cambió de pantalla
                if error is not None:
                    print(f"[AVISO] No se pudo leer la configuración de detección: {error}")
                    self._det_mensaje("det_no_server", error=True)
                    return
                self._det_listo = True
                self._url_camara_actual = config["url_camara"]
                self.v_cam_ip.set(ConfigDeteccion.ip_de_url(config["url_camara"]))
                self.v_umbral.set(config["umbral"])
                self.v_votos.set(config["votos"])
                self._det_mensaje("det_current")

            self.en_interfaz(mostrar)

        threading.Thread(target=trabajo, daemon=True).start()

    def guardar_deteccion(self):
        """Manda cámara, umbral y votos al servidor, que los aplica al instante."""
        if not getattr(self, "_det_listo", False):
            self.toast_msg("✖ " + self.t("det_no_server"), 3000)
            self._cargar_deteccion()                    # reintenta leer, por si el servidor volvió
            return
        try:
            votos = int(self.v_votos.get())
        except (tk.TclError, ValueError):
            self.toast_msg("✖ " + self.t("det_votes"), 3000)
            return
        url = ConfigDeteccion.url_con_ip(self._url_camara_actual, self.v_cam_ip.get())
        umbral = round(self.v_umbral.get(), 2)
        try:
            ConfigDeteccion.validar(url, umbral, votos)
        except ValueError as error:
            self.toast_msg(f"✖ {error}", 3500)
            return
        self._det_mensaje("det_saving")

        def trabajo():
            try:
                aplicado = ConfigDeteccion.guardar(url, umbral, votos)
            except Exception as error:
                print(f"[ERROR] No se pudo enviar la configuración de detección: {error}")
                detalle = f"\n{error}"
                self.en_interfaz(lambda: (self._det_mensaje("det_error", error=True, extra=detalle),
                                          self.toast_msg("✖ " + self.t("det_error"), 3500)))
                return
            print(f"[INFO] El servidor aplicó: {aplicado}")

            def mostrar():
                self._url_camara_actual = aplicado["url_camara"]
                self._det_mensaje("det_applied")
                self.toast_msg("✔ " + self.t("det_applied"), 3000)

            self.en_interfaz(mostrar)

        threading.Thread(target=trabajo, daemon=True).start()

    def probar_servidor(self):
        """Prueba (en segundo plano) la base de datos y el video de la IP escrita,
        sin guardarla todavía."""
        ip = self.v_ip.get().strip()
        if not ip:
            self.toast_msg("✖ " + self.t("server_invalid"), 3000)
            return
        self.lbl_prueba.configure(text="⏳ " + self.t("server_testing"), fg=self.p["MUTED"])

        def trabajo():
            try:
                Database.probar_conexion(host=ip)
                base = True
            except Exception as error:
                print(f"[AVISO] Prueba de la base en {ip}: {error}")
                base = False
            try:
                with urllib.request.urlopen(Ajustes.url_estado(ip), timeout=3) as r:
                    video = json.loads(r.read().decode()).get("estado")
            except Exception:
                video = None

            def mostrar():
                try:
                    if not self.lbl_prueba.winfo_exists():
                        return
                except tk.TclError:
                    return
                lineas = [("✔ " if base else "✖ ") + self.t("server_db_ok" if base else "server_db_fail"),
                          ("✔ " if video else "✖ ") + self.t("server_video_ok" if video else "server_video_fail")]
                if not base:                            # el ingreso al panel se valida en la base
                    lineas.append("⚠ " + self.t("server_lockout"))
                todo_bien = base and video
                self.lbl_prueba.configure(text="\n".join(lineas),
                                          fg=self.p["TEXT"] if todo_bien else self.p["CTA"])

            self.en_interfaz(mostrar)

        threading.Thread(target=trabajo, daemon=True).start()

    def guardar_ip_servidor(self):
        """Guarda la IP y la app empieza a usarla al tiro (sin reiniciar)."""
        try:
            ip = Ajustes.guardar_ip(self.v_ip.get())
        except ValueError:
            self.toast_msg("✖ " + self.t("server_invalid"), 3000)
            return
        except OSError as error:
            self.toast_msg(f"✖ {error}", 4000)
            return
        print(f"[INFO] Nueva IP del servidor: {ip}")
        # Video en vivo: se reconecta solo a la nueva dirección
        self.url_camara = Ajustes.url_video(ip)
        self.motor.configurar(url=self.url_camara)
        # Avistamientos y "Aves de hoy": las próximas consultas ya van al nuevo servidor
        self.receptor.reiniciar()
        Historial._invalidar_cache()
        Historial.precargar()
        self.toast_msg("✔ " + self.t("server_saved"), 3000)
        self.probar_servidor()
        self._cargar_deteccion()                    # la configuración del nuevo servidor

    # =================================================================
    # Edición de un ave
    # =================================================================
    def _pregenerar_voz_ficha(self, textos):
        """Deja lista en disco la lectura de la ficha ("Léemelo") con los textos recién
        guardados, en los dos idiomas. Kokoro la genera en segundo plano y sin sonar,
        así el visitante la escucha al instante. Si no hay Kokoro, no hace nada."""
        narrador = getattr(self, "narrador", None)
        if narrador is None or not hasattr(narrador, "pregenerar"):
            return
        for lang, t in textos.items():
            if lang in Idiomas.TEXTOS and t.get("nombre"):
                dato = Idiomas.TEXTOS[lang]["voz_dato"]
                narrador.pregenerar(f"{t['nombre']}. {t.get('descripcion', '')} {dato} {t.get('dato', '')}", lang)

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
        area = self._marco_admin("aves")
        cont = self._scroll(area)
        cabecera = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=18)
        cabecera.pack(fill="x")
        self._titulo_admin(cabecera, f"{self.t('admin_edit_title')}: {ave['nombre']}",
                           migas=[(self.t("admin_menu_birds").split("  ")[-1], "admin_aves"), (ave["nombre"], None)])
        c = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=6)
        c.pack(fill="both", expand=True)
        c.columnconfigure(1, weight=1)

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

        # Estado de conservación (UICN): se elige de una lista, en la base va el código
        cons_original = ave.get("conservacion", Conservacion.SIN_DATO)
        v_cons = tk.StringVar(value=f"{Conservacion.nombre(cons_original, self.lang)} ({cons_original})")
        titulo(izq, "conservation")
        cb_cons = ttk.Combobox(izq, textvariable=v_cons, state="readonly",
                               values=Conservacion.opciones(self.lang))
        cb_cons.pack(fill="x")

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
            datos["extra"] = (v_estado.get(), v_cons.get(), v_imagen.get().strip(), v_audio.get().strip())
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
            cb_cons.configure(state="readonly" if si else "disabled")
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
            estado, cons_texto, imagen, audio = datos["extra"]
            activa = estado == self.t("active")
            conservacion = Conservacion.codigo_de_opcion(cons_texto)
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
                ave["conservacion"] = conservacion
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
                    Textos.guardar_ave(ave["id"], textos, img, aud, activa, conservacion)
                    self._pregenerar_voz_ficha(textos)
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
