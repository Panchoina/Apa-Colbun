# =====================================================================
# Vistas/Narracion.py — voz de la aplicación (accesibilidad).
#
# Contiene: qué dice el narrador al entrar a una pantalla y al pasar el mouse o
# presionar un botón. La voz en sí está en Componentes/Narrador.py.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
#
# Atributos opcionales que un widget puede tener para el narrador:
#   w._voz  = "texto"   lo que se dice en vez del texto visible (por ejemplo, en un Canvas)
#   w._mudo = True      el widget no se narra (por ejemplo, el botón Pausar de la lectura)
# =====================================================================
import re
import time
import tkinter as tk

from Negocio import Historial

PAUSA_VOZ_MS = 250          # espera antes de hablar al pasar el mouse (evita hablar al cruzar botones)
OLVIDO_VOZ_MS = 1500        # tras este tiempo se puede repetir la misma frase
MAX_LETRAS_ETIQUETA = 60    # las etiquetas más largas no se leen al pasar el mouse


class Narracion:
    """Todo lo que el narrador dice por su cuenta."""

    def hablar(self, texto, forzar=False, avisar=True):
        """Dice `texto` si la voz está activada (o si `forzar`, por ejemplo "Léemelo").
        Si no hay voz instalada y `avisar`, muestra un mensaje en pantalla."""
        if not (self.narrar or forzar):
            return
        if not self.narrador.decir(texto, idioma=self.lang) and avisar:
            self.toast_msg(self.t("no_tts"), 5000)

    # ---------- Narrador al pasar el mouse o presionar ----------
    @staticmethod
    def _limpiar_voz(texto):
        """Quita emojis y símbolos (la voz los leería en voz alta) y espacios repetidos."""
        texto = re.sub(r"[^\w\s.,!?:'’¿¡/·-]", " ", str(texto))
        return re.sub(r"\s+", " ", texto).strip()

    def _texto_voz(self, w):
        """Qué se debe decir de un widget (o None si no se narra)."""
        if getattr(w, "_mudo", False):
            return None
        voz = getattr(w, "_voz", None)
        if voz:
            return voz
        try:
            if isinstance(w, tk.Button):
                texto = w.cget("text")
            elif isinstance(w, tk.Label) and len(str(w.cget("text"))) <= MAX_LETRAS_ETIQUETA:
                texto = w.cget("text")
            else:
                return None
        except tk.TclError:
            return None
        return self._limpiar_voz(texto) or None

    def _programar_voz(self, texto):
        """Dice `texto` tras una pausa breve (evita que hable al cruzar rápido varios botones)."""
        # No interrumpe una lectura larga en curso (ver "Léemelo" en Vistas/Detalle.py)
        if not self.narrar or not texto or time.monotonic() < self._silencio_hasta:
            return
        if self._job_voz:
            self.app.after_cancel(self._job_voz)
            self._job_voz = None
        if texto != self._ultimo_voz:               # no repetir la misma frase seguida
            self._job_voz = self.app.after(PAUSA_VOZ_MS, lambda: self._decir_voz(texto))

    def _voz_entrar(self, e):
        """Evento global <Enter>: el mouse entró a un widget."""
        if self.narrar:
            self._programar_voz(self._texto_voz(e.widget))

    def _voz_click(self, e):
        """Evento global <Button-1>: al presionar un botón se dice de inmediato."""
        if not self.narrar or not isinstance(e.widget, tk.Button):
            return
        texto = self._texto_voz(e.widget)
        if texto:
            self._decir_voz(texto)

    def _decir_voz(self, texto):
        self._job_voz = None
        self._ultimo_voz = texto
        self.hablar(texto, avisar=False)
        self.app.after(OLVIDO_VOZ_MS, lambda: setattr(self, "_ultimo_voz", None))

    # ---------- Presentación de cada pantalla ----------
    def anunciar(self):
        """Lo que dice el narrador al llegar a una pantalla."""
        v, ave = self.vista, self.ave_actual
        if v == "inicio":
            texto = self.t("intro_home")
        elif v == "ave" and ave:
            texto = f"{ave['nombre']}. {ave['descripcion']} {self.t('voz_dato')} {ave['dato']}"
        elif v == "historial":
            filas = Historial.obtener_avistamientos_hoy()
            n = len(Historial.resumir_por_ave(filas))
            texto = self.t("voz_hoy").format(s=len(filas), n=n)
        elif v.startswith("config"):
            texto = self.t("intro_settings")
        else:
            return                                  # trivia y admin no se anuncian
                                                    # (la cámara se anuncia al abrir su ventana)
        self.hablar(texto)
