# =====================================================================
# Componentes/Narrador.py — voz de la aplicación (accesibilidad).
#
# Voz principal: Kokoro TTS (Kokoro-82M, voz neuronal de alta calidad) con caché en disco.
# Hay dos voces a elegir en Configuración (Config.VOCES_NARRADOR):
#   * mujer:  español 'ef_dora'  ·  inglés 'af_heart'
#   * hombre: español 'em_alex'  ·  inglés 'am_michael'
#
# Cómo decide qué hacer con cada frase:
#   1. Si la frase ya está pre-generada en Style/Voz/<voz>/<idioma>/<hash>.wav, suena AL INSTANTE
#      (se lee del disco; no usa procesador). Los audios se crean con pregenerar_audios.py.
#   2. Si no está, Kokoro la sintetiza en un hilo aparte, la va reproduciendo mientras la
#      genera y la guarda en disco: la próxima vez ya es instantánea.
#   3. Si Kokoro no está instalado (o falla), se usa la voz de Windows (System.Speech),
#      así la interfaz nunca se queda muda. En otros sistemas, pyttsx3.
#
# Cada frase nueva interrumpe a la anterior. `decir` devuelve False solo si no hay
# ninguna voz disponible.
# =====================================================================
import base64
import os
import queue
import re
import subprocess
import sys
import threading
import warnings
import wave

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

from Config import VOCES_NARRADOR, VOZ_INICIAL, obtener_ruta_audio_voz

import numpy as np

try:
    import sounddevice as sd
    AUDIO_DISPONIBLE = True
except Exception as error:
    print(f"[AVISO] sounddevice no disponible ({error}): se usará la voz de Windows.")
    AUDIO_DISPONIBLE = False

try:
    from kokoro import KPipeline
    KOKORO_DISPONIBLE = True
except Exception as error:
    print(f"[AVISO] Kokoro TTS no disponible ({error}): se usarán los audios ya generados y, si falta alguno, la voz de Windows.")
    KOKORO_DISPONIBLE = False

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

FRECUENCIA = 24000      # Kokoro genera audio a 24 kHz


def limpiar_texto(texto):
    """Quita emojis y símbolos que la voz leería en voz alta. Es la misma limpieza que usa
    Config.obtener_ruta_audio_voz, así el texto hablado y el nombre del archivo coinciden."""
    texto = re.sub(r"[^\w\s.,!?:'’¿¡/·\-()«»\"“”]", " ", str(texto))
    return re.sub(r"\s+", " ", texto).strip()


def _a_numpy(audio):
    """Tensor de PyTorch o lista -> arreglo float32 de una dimensión."""
    if hasattr(audio, "cpu"):
        audio = audio.cpu().numpy()
    return np.asarray(audio, dtype=np.float32).flatten()


def _leer_wav(ruta):
    """Lee un .wav PCM de 16 bits y lo devuelve como float32 entre -1 y 1."""
    try:
        with wave.open(ruta, "rb") as wf:
            datos = wf.readframes(wf.getnframes())
            ancho = wf.getsampwidth()
        if ancho == 2:
            return np.frombuffer(datos, dtype=np.int16).astype(np.float32) / 32768.0
        if ancho == 4:
            return np.frombuffer(datos, dtype=np.float32)
        return (np.frombuffer(datos, dtype=np.uint8).astype(np.float32) - 128) / 128.0
    except Exception as error:
        print(f"[AVISO] No se pudo leer el archivo de voz {ruta}: {error}")
        return None


def guardar_wav(ruta, audio, frecuencia=FRECUENCIA):
    """Guarda el audio como .wav PCM de 16 bits mono (lo usa también pregenerar_audios.py)."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    datos = (np.clip(_a_numpy(audio), -1.0, 1.0) * 32767.0).astype(np.int16)
    temporal = ruta + ".tmp"
    with wave.open(temporal, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(frecuencia)
        wf.writeframes(datos.tobytes())
    os.replace(temporal, ruta)      # así nunca queda un .wav a medio escribir


# ---------------------------------------------------------------------
# Salida de audio (sounddevice): reproduce, pausa y corta sin bloquear
# ---------------------------------------------------------------------
class _ReproductorAudio:
    def __init__(self, frecuencia=FRECUENCIA):
        self._lock = threading.Lock()
        self._trozos = []
        self._pos = 0
        self._pausado = False
        self._stream = None
        try:
            self._stream = sd.OutputStream(samplerate=frecuencia, channels=1, dtype="float32",
                                           callback=self._callback)
            self._stream.start()
        except Exception as error:
            print(f"[AVISO] No se pudo abrir la salida de audio: {error}")
            self._stream = None

    @property
    def listo(self):
        return self._stream is not None

    def _callback(self, salida, frames, _tiempo, _estado):
        with self._lock:
            lleno = 0
            while not self._pausado and lleno < frames and self._trozos:
                actual = self._trozos[0]
                n = min(len(actual) - self._pos, frames - lleno)
                salida[lleno:lleno + n, 0] = actual[self._pos:self._pos + n]
                lleno += n
                self._pos += n
                if self._pos >= len(actual):
                    self._trozos.pop(0)
                    self._pos = 0
            salida[lleno:, 0] = 0

    def agregar(self, audio):
        if audio is not None:
            with self._lock:
                self._trozos.append(_a_numpy(audio))

    def pausar(self):
        with self._lock:
            self._pausado = True

    def reanudar(self):
        with self._lock:
            self._pausado = False

    def callar(self):
        with self._lock:
            self._trozos.clear()
            self._pos = 0
            self._pausado = False

    def cerrar(self):
        self.callar()
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None


# ---------------------------------------------------------------------
# Voz de respaldo: la del sistema (Windows: System.Speech; otros: pyttsx3)
# ---------------------------------------------------------------------
_SCRIPT_PS = r"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.Rate = %RATE%
$cur = ''
[Console]::Out.WriteLine('listo'); [Console]::Out.Flush()
while (($l = [Console]::In.ReadLine()) -ne $null) {
  $p = $l.Split('|', 3)
  if ($p[0] -eq 'pause') { if ($s.State -eq 'Speaking') { $s.Pause() }; continue }
  if ($p[0] -eq 'resume') { if ($s.State -eq 'Paused') { $s.Resume() }; continue }
  if ($s.State -eq 'Paused') { $s.Resume() }
  $s.SpeakAsyncCancelAll()
  if ($p[0] -eq 'stop') { continue }
  if (($p[0] + $p[1]) -ne $cur) {
    $cur = $p[0] + $p[1]
    $voces = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $p[0] }
    $v = $voces | Where-Object { $_.VoiceInfo.Gender -eq $p[1] } | Select-Object -First 1
    if (-not $v) { $v = $voces | Select-Object -First 1 }
    if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }
  }
  $t = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($p[2]))
  [void]$s.SpeakAsync($t)
}
"""

PALABRAS_VOZ = {
    "en": ("english", "en_", "en-", "en us", "united states", "great britain"),
    "es": ("spanish", "español", "es_", "es-", "sabina", "helena", "pablo", "raul", "laura"),
}


class _VozSistema:
    """La voz que tenía antes la aplicación. Se usa solo cuando Kokoro no puede hablar."""

    def __init__(self, ppm=165):
        self.ppm = ppm                      # palabras por minuto
        self.disponible = sys.platform == "win32" or pyttsx3 is not None
        self._ps = None                     # proceso de PowerShell (Windows)
        self._lock = threading.Lock()
        self._cola = queue.Queue()          # respaldo pyttsx3
        self._motor = None
        self._hilo = None
        self._hablando = False
        self._voces = []
        self._voz_actual = None
        self.genero = "mujer"               # lo cambia Narrador.cambiar_voz

    # ----- Windows: PowerShell que queda abierto -----
    def _abrir_ps(self):
        if self._ps is not None and self._ps.poll() is None:
            return True
        ritmo = max(-4, min(4, round((self.ppm - 165) / 25)))   # 165 ppm ≈ Rate 0
        try:
            self._ps = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-Command", _SCRIPT_PS.replace("%RATE%", str(ritmo))],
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

    def _revisar_voz_windows(self, idioma, genero):
        """Una vez por idioma y género: si Windows no tiene una voz así instalada, lo dice en
        la consola (Windows en español suele traer solo voces de mujer: Helena, Sabina)."""
        if not hasattr(self, "_revisadas"):
            self._revisadas = set()
        if (idioma, genero) in self._revisadas:
            return
        self._revisadas.add((idioma, genero))

        def revisar():
            try:
                salida = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer)"
                     ".GetInstalledVoices() | % { $_.VoiceInfo.Culture.TwoLetterISOLanguageName + '|' + "
                     "$_.VoiceInfo.Gender + '|' + $_.VoiceInfo.Name }"],
                    capture_output=True, text=True, timeout=20, creationflags=0x08000000).stdout
                voces = [l.strip().split("|") for l in salida.splitlines() if l.count("|") == 2]
                if not any(v[0] == idioma and v[1] == genero for v in voces):
                    nombres = ", ".join(f"{v[2]} ({v[1]})" for v in voces if v[0] == idioma) or "ninguna"
                    print(f"[AVISO] Windows no tiene una voz {'de hombre' if genero == 'Male' else 'de mujer'} "
                          f"en '{idioma}' (tiene: {nombres}). Se usará otra voz del idioma.")
            except Exception:
                pass

        threading.Thread(target=revisar, daemon=True).start()

    # ----- otros sistemas: pyttsx3 -----
    def _bucle(self):
        try:
            motor = pyttsx3.init()
            motor.setProperty("rate", self.ppm)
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
                self._poner_voz(motor, idioma, self.genero)
                self._hablando = True
                motor.say(texto)
                motor.runAndWait()
            except Exception as error:
                print(f"[AVISO] Error de voz: {error}")
            finally:
                self._hablando = False

    def _poner_voz(self, motor, idioma, genero="mujer"):
        if (idioma, genero) == self._voz_actual:
            return
        self._voz_actual = (idioma, genero)
        del_idioma = [v for v in self._voces
                      if any(k in f"{v.id} {v.name}".lower() for k in PALABRAS_VOZ.get(idioma, ()))]
        buscado = "male" if genero == "hombre" else "female"
        for voz in del_idioma:                      # primero una del idioma y del género pedido
            if str(getattr(voz, "gender", "") or "").lower() == buscado:
                motor.setProperty("voice", voz.id)
                return
        if del_idioma:
            motor.setProperty("voice", del_idioma[0].id)

    # ----- API -----
    def decir(self, texto, idioma):
        if not self.disponible:
            return False
        if sys.platform == "win32":
            b64 = base64.b64encode(texto.encode("utf-8")).decode("ascii")
            genero = "Male" if self.genero == "hombre" else "Female"
            self._revisar_voz_windows(idioma, genero)
            return self._enviar_ps(f"{idioma}|{genero}|{b64}")
        if self._hilo is None:
            self._hilo = threading.Thread(target=self._bucle, daemon=True)
            self._hilo.start()
        self.callar()
        self._cola.put((texto, idioma))
        return True

    def pausar(self):
        if sys.platform == "win32":
            if self._ps is not None:
                self._enviar_ps("pause|")
        else:
            self.callar()                   # pyttsx3 no sabe pausar: se detiene

    def reanudar(self):
        if sys.platform == "win32" and self._ps is not None:
            self._enviar_ps("resume|")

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


# ---------------------------------------------------------------------
# Narrador: lo que usa la interfaz
# ---------------------------------------------------------------------
class Narrador:
    REPO_ID = "hexgrad/Kokoro-82M"
    CODIGO_KOKORO = {"es": "e", "en": "a"}

    def __init__(self, velocidad=1.0, voz=VOZ_INICIAL):
        self.voz = voz if voz in VOCES_NARRADOR else VOZ_INICIAL   # "mujer" u "hombre"
        # Acepta un factor (0.5 a 2.0) o palabras por minuto (165 = normal)
        if isinstance(velocidad, (int, float)) and velocidad > 10:
            self.velocidad = max(0.7, min(1.5, 1.0 + (velocidad - 165) / 250.0))
            ppm = velocidad
        elif isinstance(velocidad, (int, float)) and 0.5 <= velocidad <= 2.0:
            self.velocidad = float(velocidad)
            ppm = round(165 * self.velocidad)
        else:
            self.velocidad, ppm = 1.0, 165

        self._sistema = _VozSistema(ppm)
        self._sistema.genero = self.voz
        self._player = _ReproductorAudio() if AUDIO_DISPONIBLE else None
        if self._player is not None and not self._player.listo:
            self._player = None
        self.disponible = self._player is not None or self._sistema.disponible

        self._lock = threading.Lock()
        self._gen_id = 0                    # sube cada vez que algo interrumpe la voz
        self._cola = queue.Queue()          # frases que Kokoro debe sintetizar
        self._pipelines = None              # Kokoro se carga recién la primera vez que hace falta
        self._kokoro_fallo = not KOKORO_DISPONIBLE
        self._voces_fallidas = set()         # (voz, idioma) que Kokoro no pudo cargar
        self._hilo = None
        if self._player is not None and KOKORO_DISPONIBLE:
            self._hilo = threading.Thread(target=self._bucle_trabajo, daemon=True)
            self._hilo.start()

    @property
    def _kokoro_usable(self):
        return self._hilo is not None and not self._kokoro_fallo

    # ---------------- Kokoro (carga perezosa) ----------------
    def _asegurar_modelos(self):
        if self._pipelines is not None:
            return True
        if self._kokoro_fallo:
            return False
        try:
            print("[INFO] Cargando Kokoro TTS para generar una frase nueva…")
            es = KPipeline(lang_code=self.CODIGO_KOKORO["es"], repo_id=self.REPO_ID)
            en = KPipeline(lang_code=self.CODIGO_KOKORO["en"], repo_id=self.REPO_ID, model=es.model)
            self._pipelines = {"es": es, "en": en}
            # Cada voz (mujer/hombre, español/inglés) se carga POR SEPARADO: si una no se
            # puede descargar (la primera vez Kokoro la baja de Internet), las demás siguen
            # funcionando y solo esa usa el respaldo.
            for voz, voces in VOCES_NARRADOR.items():
                for idioma, nombre in voces.items():
                    try:
                        self._pipelines[idioma].load_voice(nombre)
                        print(f"[OK] Voz de Kokoro lista: {voz} / {idioma} ({nombre})")
                    except Exception as error:
                        self._voces_fallidas.add((voz, idioma))
                        print(f"[AVISO] No se pudo cargar la voz '{nombre}' ({voz} / {idioma}): {error}\n"
                              f"        Se necesita Internet UNA vez para descargarla (o correr "
                              f"pregenerar_audios.py --voz {voz} en un PC con Internet).")
            print("[OK] Kokoro TTS listo.")
            return True
        except Exception as error:
            print(f"[ERROR] No se pudo iniciar Kokoro TTS ({error}): se usará la voz de Windows.")
            self._kokoro_fallo = True
            return False

    def _sigue_vigente(self, gen_id):
        with self._lock:
            return gen_id == self._gen_id

    # ---------------- hilo de síntesis ----------------
    def _bucle_trabajo(self):
        while True:
            item = self._cola.get()
            if item is None:
                break
            gen_id, texto, idioma, ruta, reproducir, voz = item
            if reproducir and not self._sigue_vigente(gen_id):
                continue                    # el visitante ya pasó a otra cosa
            if not self._asegurar_modelos() or (voz, idioma) in self._voces_fallidas:
                if reproducir and self._sigue_vigente(gen_id):
                    print(f"[VOZ/{idioma}/{voz}] (voz de Windows: Kokoro no tiene esta voz) {texto[:60]}")
                    self._sistema.decir(texto, idioma)
                continue
            try:
                self._sintetizar(gen_id, texto, idioma, ruta, reproducir, voz)
            except Exception as error:
                print(f"[AVISO] Kokoro no pudo generar la frase ({error})")
                if reproducir and self._sigue_vigente(gen_id):
                    self._sistema.decir(texto, idioma)

    def _sintetizar(self, gen_id, texto, idioma, ruta, reproducir, voz):
        trozos = []
        nombre_voz = VOCES_NARRADOR[voz][idioma]
        for res in self._pipelines[idioma](texto, voice=nombre_voz, speed=self.velocidad):
            if reproducir and not self._sigue_vigente(gen_id):
                return                      # interrumpido: no se guarda un audio incompleto
            if res.output is None or res.output.audio is None:
                continue
            audio = _a_numpy(res.output.audio)
            trozos.append(audio)
            if reproducir:
                with self._lock:
                    if gen_id == self._gen_id:
                        self._player.agregar(audio)
        if trozos and ruta:
            guardar_wav(ruta, np.concatenate(trozos))
            print(f"[VOZ] Guardada en caché: {os.path.basename(ruta)}")

    # ---------------- API pública ----------------
    @staticmethod
    def _normalizar_idioma(idioma):
        return "en" if str(idioma or "").lower().strip().startswith("en") else "es"

    def cambiar_voz(self, voz):
        """Elige la voz del narrador: "mujer" u "hombre" (la frase en curso se corta)."""
        if voz not in VOCES_NARRADOR or voz == self.voz:
            return
        self.callar()
        self.voz = voz
        self._sistema.genero = voz

    def decir(self, texto, interrumpir=True, idioma="es"):
        """Habla `texto`. Devuelve False si no hay ninguna voz disponible."""
        if not self.disponible or not texto:
            return False
        idioma = self._normalizar_idioma(idioma)
        limpio = limpiar_texto(texto)
        if not limpio:
            return False
        if interrumpir:
            self.callar()
        with self._lock:
            gen_id = self._gen_id

        voz = self.voz
        ruta = obtener_ruta_audio_voz(limpio, idioma, voz)
        # 1) Ya generada en disco: suena al instante
        if self._player is not None and ruta and os.path.isfile(ruta):
            audio = _leer_wav(ruta)
            if audio is not None:
                with self._lock:
                    if gen_id == self._gen_id:
                        self._player.agregar(audio)
                return True
        # 2) Frase nueva: Kokoro la genera, la reproduce y la guarda
        if self._kokoro_usable:
            print(f"[VOZ/{idioma}/{voz}] (Kokoro generando) {limpio[:70]}")
            self._cola.put((gen_id, limpio, idioma, ruta, True, voz))
            return True
        # 3) Sin Kokoro: voz de Windows
        print(f"[VOZ/{idioma}/{voz}] (voz de Windows: Kokoro no está disponible) {limpio[:70]}")
        return self._sistema.decir(limpio, idioma)

    def pregenerar(self, texto, idioma="es"):
        """Genera y guarda en disco el audio de `texto` SIN reproducirlo (lo usa el panel
        del personal al editar un ave), con las dos voces. No hace nada si ya existe o si
        no hay Kokoro."""
        if not self._kokoro_usable or not texto:
            return False
        idioma = self._normalizar_idioma(idioma)
        limpio = limpiar_texto(texto)
        agregado = False
        for voz in VOCES_NARRADOR:
            ruta = obtener_ruta_audio_voz(limpio, idioma, voz)
            if ruta and not os.path.isfile(ruta):
                self._cola.put((None, limpio, idioma, ruta, False, voz))
                agregado = True
        return agregado

    def pausar(self):
        """Pausa la lectura en curso (se retoma con reanudar)."""
        if self._player is not None:
            self._player.pausar()
        self._sistema.pausar()
        return True

    def reanudar(self):
        if self._player is not None:
            self._player.reanudar()
        self._sistema.reanudar()
        return True

    def callar(self):
        """Corta la voz de inmediato y descarta las frases pendientes (no las pre-generaciones)."""
        with self._lock:
            self._gen_id += 1
            if self._player is not None:
                self._player.callar()
        pendientes = []
        try:
            while True:
                item = self._cola.get_nowait()
                if item is not None and not item[4]:
                    pendientes.append(item)     # pre-generación del panel: se conserva
        except queue.Empty:
            pass
        for item in pendientes:
            self._cola.put(item)
        self._sistema.callar()

    def cerrar(self):
        self.callar()
        if self._player is not None:
            self._player.cerrar()
            self._player = None
        if self._hilo is not None:
            self._cola.put(None)
            self._hilo = None
        self._sistema.cerrar()
