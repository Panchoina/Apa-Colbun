"""
Narrador.py — voz de la aplicación (accesibilidad).

En Windows usa la voz del sistema (System.Speech) mediante un proceso de PowerShell
que queda abierto: no hay que instalar nada y la interfaz nunca se queda esperando.
Cada frase nueva interrumpe a la anterior. En otros sistemas intenta usar pyttsx3
(pip install pyttsx3). Si no hay ninguna voz disponible, `decir` devuelve False.
"""
import base64
import queue
import subprocess
import sys
import threading

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

_SCRIPT = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = %RATE%
$cur = ''
[Console]::Out.WriteLine('listo'); [Console]::Out.Flush()
while (($l = [Console]::In.ReadLine()) -ne $null) {
  $p = $l.Split('|', 2)
  if ($p[0] -eq 'pause') { if ($s.State -eq 'Speaking') { $s.Pause() }; continue }
  if ($p[0] -eq 'resume') { if ($s.State -eq 'Paused') { $s.Resume() }; continue }
  if ($s.State -eq 'Paused') { $s.Resume() }
  $s.SpeakAsyncCancelAll()
  if ($p[0] -eq 'stop') { continue }
  if ($p[0] -ne $cur) {
    $cur = $p[0]
    $v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $p[0] } | Select-Object -First 1
    if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }
  }
  $t = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p[1]))
  [void]$s.SpeakAsync($t)
}
"""

PALABRAS_VOZ = {
    "en": ("english", "en_", "en-", "en us", "united states", "great britain"),
    "es": ("spanish", "español", "es_", "es-", "sabina", "helena", "pablo", "raul", "laura"),
}


class Narrador:
    def __init__(self, velocidad=165):
        self.velocidad = velocidad
        self.disponible = sys.platform == "win32" or pyttsx3 is not None
        self._ps = None            # proceso de PowerShell (Windows)
        self._lock = threading.Lock()
        # respaldo pyttsx3
        self._cola = queue.Queue()
        self._motor = None
        self._hilo = None
        self._hablando = False
        self._voces = []
        self._voz_actual = None

    # ---------------- Windows: PowerShell ----------------
    def _abrir_ps(self):
        if self._ps is not None and self._ps.poll() is None:
            return True
        # velocidad 165 palabras/min ≈ Rate 0 (rango -10 a 10)
        ritmo = max(-4, min(4, round((self.velocidad - 165) / 25)))
        guion = _SCRIPT.replace("%RATE%", str(ritmo))
        try:
            self._ps = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-Command", guion],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=0x08000000)   # CREATE_NO_WINDOW
            return True
        except Exception as error:
            print(f"[AVISO] No se pudo iniciar la voz de Windows: {error}")
            self._ps = None
            return False

    def _enviar_ps(self, linea):
        with self._lock:
            if not self._abrir_ps():
                return False
            try:
                self._ps.stdin.write((linea + "\n").encode("ascii"))
                self._ps.stdin.flush()
                return True
            except Exception as error:
                print(f"[AVISO] Se perdió la voz de Windows ({error}); se reiniciará.")
                self._ps = None
                return False

    # ---------------- respaldo: pyttsx3 ----------------
    def _bucle(self):
        try:
            motor = pyttsx3.init()
            motor.setProperty("rate", self.velocidad)
            self._voces = motor.getProperty("voices")
        except Exception as error:
            print(f"[AVISO] No se pudo iniciar la voz: {error}")
            self.disponible = False
            return
        self._motor = motor
        while True:
            item = self._cola.get()
            if item is None:
                break
            texto, idioma = item
            try:
                self._poner_voz(motor, idioma)
                self._hablando = True
                motor.say(texto)
                motor.runAndWait()
            except Exception as error:
                print(f"[AVISO] Error de voz: {error}")
            finally:
                self._hablando = False

    def _poner_voz(self, motor, idioma):
        if idioma == self._voz_actual:
            return
        self._voz_actual = idioma
        for voz in self._voces:
            if any(k in f"{voz.id} {voz.name}".lower() for k in PALABRAS_VOZ.get(idioma, ())):
                motor.setProperty("voice", voz.id)
                return

    # ---------------- API ----------------
    def decir(self, texto, interrumpir=True, idioma="en"):
        """Habla `texto`. Devuelve False si la voz no está disponible."""
        if not self.disponible or not texto:
            return False
        print(f"[VOZ/{idioma}] {texto[:70]}")
        if sys.platform == "win32":
            b64 = base64.b64encode(texto.encode("utf-8")).decode("ascii")
            return self._enviar_ps(f"{idioma}|{b64}")
        if self._hilo is None:
            self._hilo = threading.Thread(target=self._bucle, daemon=True)
            self._hilo.start()
        if interrumpir:
            self.callar()
        self._cola.put((texto, idioma))
        return True

    def pausar(self):
        """Pausa la lectura en curso. En sistemas sin pausa (pyttsx3) la detiene."""
        if sys.platform == "win32":
            if self._ps is not None:
                self._enviar_ps("pause|")
            return True
        self.callar()
        return False

    def reanudar(self):
        if sys.platform == "win32" and self._ps is not None:
            return self._enviar_ps("resume|")
        return False

    def callar(self):
        if sys.platform == "win32":
            if self._ps is not None:
                self._enviar_ps("stop|")
            return
        try:
            while True:
                self._cola.get_nowait()
        except queue.Empty:
            pass
        if self._hablando and self._motor is not None:
            try:
                self._motor.stop()
            except Exception:
                pass

    def cerrar(self):
        if sys.platform == "win32":
            if self._ps is not None:
                try:
                    self._ps.stdin.close()
                    self._ps.terminate()
                except Exception:
                    pass
                self._ps = None
            return
        self.callar()
        if self._hilo is not None:
            self._cola.put(None)
