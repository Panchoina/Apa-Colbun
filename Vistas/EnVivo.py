# =====================================================================
# Vistas/EnVivo.py — cámara en vivo.
#
# Contiene: video del motor de detección y tarjeta de "nuevo avistamiento".
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import tkinter as tk

from PIL import Image, ImageOps, ImageTk

try:
    import cv2
except ImportError:
    cv2 = None


# Colores de la "píldora" que indica el origen del video
COLOR_EN_VIVO = ("#20A464", "#FFFFFF")      # verde: cámara IP conectada
COLOR_GRABADO = ("#F6AA16", "#2B2F33")      # ámbar: video de respaldo
REFRESCO_VIDEO_MS = 30                      # cada cuánto se revisa si hay un cuadro nuevo
TARJETA_VISIBLE_MS = 8000                   # cuánto dura la tarjeta de "nuevo avistamiento"


class VistaEnVivo:
    """Video del motor de detección con los recuadros de las aves detectadas."""

    def vista_envivo(self):
        p = self.p
        # ---------- Recuadro del video ----------
        marco = tk.Frame(self.contenido, bg=p["VIDEO"])
        marco.pack(fill="both", expand=True, padx=18, pady=18)
        self.lbl_video = tk.Label(marco, bg=p["VIDEO"], fg="#C5CDD8", font=self.f(14),
                                  text=self.t("live_connecting"))
        self.lbl_video.pack(fill="both", expand=True)
        self._foto_video, self._n_video = None, -1
        # "Píldora" arriba a la izquierda: EN VIVO o video grabado
        self.pill_cam = tk.Label(marco, text="", bg=COLOR_EN_VIVO[0], fg=COLOR_EN_VIVO[1],
                                 font=self.f(10, True), padx=12, pady=6)
        self.pill_cam.place(x=16, y=16)

        # Tarjeta no invasiva de "nuevo avistamiento" (aparece abajo a la derecha y se oculta sola)
        t = self.tarjeta_cam = tk.Frame(marco, bg=p["SURFACE"], highlightthickness=2,
                                        highlightbackground=p["C3"], cursor="hand2")
        self.cam_foto = tk.Label(t, bg=p["PLACEHOLDER"])
        self.cam_foto.pack(side="left")
        textos = tk.Frame(t, bg=p["SURFACE"], padx=14)
        textos.pack(side="left")
        tk.Label(textos, text=self.t("new_sighting"), bg=p["SURFACE"], fg=p["MUTED"],
                 font=self.f(9, True)).pack(anchor="w")
        self.cam_nombre = tk.Label(textos, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(14, True),
                                   wraplength=220, justify="left")
        self.cam_nombre.pack(anchor="w")
        self.cam_hora = tk.Label(textos, bg=p["SURFACE"], fg=p["MUTED"], font=self.f(10))
        self.cam_hora.pack(anchor="w")
        # Tocar la tarjeta la cierra antes de tiempo
        for w in (t, self.cam_foto, textos, *textos.winfo_children()):
            w.bind("<Button-1>", lambda e: self._ocultar_tarjeta())
        self._pintar_camara()

    def _pintar_camara(self):
        """Muestra el último cuadro del motor. Se repite cada REFRESCO_VIDEO_MS mientras
        el visitante esté en esta pantalla."""
        if self.vista != "envivo":
            return
        try:
            # Se le avisa al motor el tamaño del recuadro: así entrega el cuadro ya
            # escalado y en RGB (lo prepara en su propio hilo, no en el de la interfaz)
            ancho, alto = self.lbl_video.winfo_width(), self.lbl_video.winfo_height()
            if ancho > 50 and alto > 50:
                self.motor.tam_vista = (ancho, alto)
            rgb, estado, n = self.motor.obtener_vista()
            if cv2 is None:
                self.lbl_video.configure(text=self.t("no_cv"))
            elif rgb is not None and n != self._n_video:      # solo si llegó un cuadro nuevo
                self._n_video = n
                img = Image.fromarray(rgb)
                foto = self._foto_video
                if foto is not None and (foto.width(), foto.height()) == img.size:
                    foto.paste(img)                          # reutiliza la misma imagen de Tk
                else:
                    foto = self._foto_video = ImageTk.PhotoImage(img)
                    self.lbl_video.configure(image=foto, text="")
                    self.lbl_video.image = foto
            elif rgb is None and estado == "error":
                self.lbl_video.configure(image="", text=self.t("live_error"))
            # Píldora según el origen del video
            if estado == "connected":
                self.pill_cam.configure(text=self.t("live_on"), bg=COLOR_EN_VIVO[0], fg=COLOR_EN_VIVO[1])
                self.pill_cam.place(x=16, y=16)
            elif estado == "fallback":
                self.pill_cam.configure(text=self.t("live_rec"), bg=COLOR_GRABADO[0], fg=COLOR_GRABADO[1])
                self.pill_cam.place(x=16, y=16)
            else:
                self.pill_cam.place_forget()
            self._job_vista = self.app.after(REFRESCO_VIDEO_MS, self._pintar_camara)
        except tk.TclError:
            pass                                    # la pantalla se cerró mientras tanto

    def _nuevo_avistamiento(self, ev):
        """Tarjeta no invasiva abajo a la derecha cuando el motor confirma un ave.
        `ev` viene de motor.eventos (ver Componentes/Camara.py). Fuera de esta pantalla
        no se muestra nada: el avistamiento igual quedó guardado y aparece en "Aves de hoy"."""
        if self.vista != "envivo" or self.tarjeta_cam is None:
            return
        ave = self.ave_por_id(ev.get("id_ave"))
        nombre = ave["nombre"] if ave else ev["clase"]
        # Foto: el recorte del ave que tomó la cámara (o, si no hay, la de referencia)
        foto = None
        if cv2 is not None and ev.get("imagen") is not None:
            rgb = cv2.cvtColor(ev["imagen"], cv2.COLOR_BGR2RGB)
            foto = ImageTk.PhotoImage(ImageOps.fit(Image.fromarray(rgb), (150, 112), Image.LANCZOS))
        elif ave:
            foto = self.foto(ave["imagen"], 150, 112)
        if foto:
            self.cam_foto.configure(image=foto)
            self.cam_foto.image = foto
        self.cam_nombre.configure(text=nombre)
        self.cam_hora.configure(text=f"🕒 {self.hora(ev['momento'])}")
        # Se muestra y se programa que se oculte sola
        self.tarjeta_cam.place(relx=1.0, rely=1.0, x=-18, y=-18, anchor="se")
        self.tarjeta_cam.lift()
        if self._job_tarjeta:
            self.app.after_cancel(self._job_tarjeta)
        self._job_tarjeta = self.app.after(TARJETA_VISIBLE_MS, self._ocultar_tarjeta)
        self.hablar(f"{self.t('voz_nuevo')} {nombre}")

    def _ocultar_tarjeta(self):
        try:
            if self.tarjeta_cam is not None:
                self.tarjeta_cam.place_forget()
        except tk.TclError:
            pass
