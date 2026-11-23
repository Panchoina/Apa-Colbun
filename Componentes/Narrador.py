# =====================================================================
# Componentes/Narrador.py — voz de la aplicación con Kokoro TTS (accesibilidad).
#
# Utiliza Kokoro-82M (red neuronal moderna de síntesis de voz) y sounddevice
# con un sistema híbrido de pre-generación y caché en disco (Style/Voz/):
#   * Español: voz femenina 'ef_dora' (pipeline 'e')
#   * Inglés:  voz femenina 'af_heart' (pipeline 'a')
#
# Arquitectura:
#   1. Cuando un texto ya existe pre-generado en Style/Voz/<idioma>/<hash>.wav,
#      se lee del disco y se reproduce AL INSTANTE (latencia ~1 ms, 0% CPU).
#   2. Si un texto es nuevo o fue editado en el panel admin, se sintetiza con
#      Kokoro TTS en un hilo secundario, se reproduce y se guarda automáticamente
#      en disco para las siguientes ocasiones.
# =====================================================================
import os
import queue
import re
import sys
import threading
import warnings
import wave

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

from Config import CARPETA_VOZ, obtener_ruta_audio_voz

try:
    import numpy as np
    import sounddevice as sd
    AUDIO_DISPONIBLE = True
except Exception as error:
    print(f"[AVISO] sounddevice o numpy no disponible: {error}")
    AUDIO_DISPONIBLE = False

try:
    from kokoro import KPipeline
    KOKORO_DISPONIBLE = True
except Exception as error:
    print(f"[AVISO] Kokoro TTS no disponible: {error}")
    KOKORO_DISPONIBLE = False


def _leer_wav(ruta):
    """Lee un archivo .wav y devuelve un array float32 normalizado."""
    try:
        with wave.open(ruta, "rb") as wf:
            n_frames = wf.getnframes()
            data = wf.readframes(n_frames)
            sampwidth = wf.getsampwidth()
            if sampwidth == 2:      # 16 bits
                return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            elif sampwidth == 4:    # 32 bits float
                return np.frombuffer(data, dtype=np.float32)
            else:
                return np.frombuffer(data, dtype=np.int8).astype(np.float32) / 128.0
    except Exception as error:
        print(f"[AVISO] No se pudo leer el archivo de voz {ruta}: {error}")
        return None


def _guardar_wav(ruta, audio_array, sample_rate=24000):
    """Guarda un array float32 en disco como .wav PCM de 16 bits."""
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        if hasattr(audio_array, "cpu"):
            arr = audio_array.cpu().numpy()
        else:
            arr = np.asarray(audio_array)

        arr = arr.flatten().astype(np.float32)
        int16_data = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)

        with wave.open(ruta, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(int16_data.tobytes())
    except Exception as error:
        print(f"[AVISO] No se pudo guardar el archivo de voz {ruta}: {error}")


class _ReproductorAudio:
    """Gestiona el stream de audio en tiempo real mediante un callback de sounddevice.
    Permite pausar, reanudar y vaciar el buffer sin bloqueos ni chasquidos."""

    def __init__(self, sample_rate=24000):
        self.sample_rate = sample_rate
        self._lock = threading.Lock()
        self._chunks = []
        self._pos = 0
        self._paused = False
        self._stream = None
        self._iniciar_stream()

    def _iniciar_stream(self):
        try:
            self._stream = sd.OutputStream(
                samplerate=self.sample_rate,
                channels=1,
                dtype="float32",
                callback=self._callback
            )
            self._stream.start()
        except Exception as error:
            print(f"[AVISO] No se pudo abrir la salida de audio de sounddevice: {error}")
            self._stream = None

    def _callback(self, outdata, frames, time_info, status):
        with self._lock:
            if self._paused or not self._chunks:
                outdata.fill(0)
                return

            filled = 0
            while filled < frames and self._chunks:
                cur = self._chunks[0]
                available = len(cur) - self._pos
                needed = frames - filled

                if available <= needed:
                    outdata[filled:filled + available, 0] = cur[self._pos:]
                    filled += available
                    self._chunks.pop(0)
                    self._pos = 0
                else:
                    outdata[filled:filled + needed, 0] = cur[self._pos:self._pos + needed]
                    self._pos += needed
                    filled += needed

            if filled < frames:
                outdata[filled:, 0] = 0

    def agregar_chunk(self, chunk):
        """Agrega un fragmento de audio al buffer de reproducción."""
        if chunk is None:
            return
        if hasattr(chunk, "cpu"):
            arr = chunk.cpu().numpy().astype(np.float32)
        elif isinstance(chunk, np.ndarray):
            arr = chunk.astype(np.float32)
        else:
            arr = np.asarray(chunk, dtype=np.float32)

        if arr.ndim > 1:
            arr = arr.flatten()

        with self._lock:
            self._chunks.append(arr)

    def pausar(self):
        with self._lock:
            self._paused = True

    def reanudar(self):
        with self._lock:
            self._paused = False

    def callar(self):
        with self._lock:
            self._chunks.clear()
            self._pos = 0
            self._paused = False

    def esta_reproduciendo(self):
        with self._lock:
            return bool(self._chunks) and not self._paused

    def cerrar(self):
        self.callar()
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None


class Narrador:
    """Controlador de narración por voz híbrido (archivos en disco + Kokoro TTS)."""

    REPO_ID = "hexgrad/Kokoro-82M"
    VOCES = {
        "es": "ef_dora",    # Español (voz femenina fluida y natural)
        "en": "af_heart",   # Inglés (voz femenina de alta calidad)
    }

    def __init__(self, velocidad=1.0):
        # Normalizar velocidad si viene como palabras por minuto (antiguo 165 ppm) o factor float
        if isinstance(velocidad, (int, float)) and velocidad > 10:
            self.velocidad = max(0.7, min(1.5, 1.0 + (velocidad - 165) / 250.0))
        elif isinstance(velocidad, (int, float)) and 0.5 <= velocidad <= 2.0:
            self.velocidad = float(velocidad)
        else:
            self.velocidad = 1.0

        self.disponible = AUDIO_DISPONIBLE
        self._lock = threading.Lock()
        self._cola = queue.Queue()
        self._gen_id = 0

        self._p_es = None
        self._p_en = None
        self._cargando_kokoro = False
        self._player = None
        self._hilo = None

        if self.disponible:
            self._player = _ReproductorAudio(sample_rate=24000)
            self._hilo = threading.Thread(target=self._bucle_trabajo, daemon=True)
            self._hilo.start()

    # ---------------- Inicialización perezosa (Lazy load) de Kokoro ----------------
    def _asegurar_modelos(self):
        """Carga Kokoro TTS solo si se necesita generar un audio nuevo no guardado."""
        if not KOKORO_DISPONIBLE or self._p_es is not None:
            return self._p_es is not None

        try:
            print("[INFO] Cargando modelo Kokoro TTS para síntesis al vuelo...")
            self._p_es = KPipeline(lang_code="e", repo_id=self.REPO_ID)
            self._p_en = KPipeline(lang_code="a", repo_id=self.REPO_ID, model=self._p_es.model)
            self._p_es.load_voice(self.VOCES["es"])
            self._p_en.load_voice(self.VOCES["en"])
            print("[OK] Modelos de voz Kokoro TTS listos.")
            return True
        except Exception as error:
            print(f"[ERROR] No se pudo inicializar Kokoro TTS: {error}")
            return False

    # ---------------- Bucle de trabajo (hilo secundario) ----------------
    def _bucle_trabajo(self):
        while True:
            item = self._cola.get()
            if item is None:
                break

            gen_id, texto, idioma, ruta_guardar = item

            # Si el usuario ya cambió de pantalla o canceló, descartar
            with self._lock:
                if gen_id != self._gen_id:
                    continue

            try:
                self._sintetizar_y_guardar(gen_id, texto, idioma, ruta_guardar)
            except Exception as error:
                print(f"[AVISO] Error al sintetizar voz con Kokoro: {error}")

    def _sintetizar_y_guardar(self, gen_id, texto, idioma, ruta_guardar):
        if not self._asegurar_modelos():
            return

        pipeline = self._p_es if idioma == "es" else self._p_en
        voz = self.VOCES.get(idioma, self.VOCES["es"])

        if pipeline is None:
            return

        chunks_guardar = []
        generator = pipeline(texto, voice=voz, speed=self.velocidad)
        for res in generator:
            with self._lock:
                if gen_id != self._gen_id:
                    # Cancelado por una nueva interacción
                    return

            if res.output is not None and res.output.audio is not None:
                audio = res.output.audio
                if self._player:
                    self._player.agregar_chunk(audio)

                arr = audio.cpu().numpy().astype(np.float32) if hasattr(audio, "cpu") else np.asarray(audio, dtype=np.float32)
                chunks_guardar.append(arr.flatten())

        # Guardar en disco para que las próximas veces sea instantáneo (0 ms)
        with self._lock:
            if gen_id == self._gen_id and chunks_guardar and ruta_guardar:
                audio_completo = np.concatenate(chunks_guardar)
                _guardar_wav(ruta_guardar, audio_completo)
                print(f"[CACHE] Audio guardado en disco: {os.path.basename(ruta_guardar)}")

    # ---------------- Normalización de idioma ----------------
    @staticmethod
    def _normalizar_idioma(idioma):
        if not idioma:
            return "es"
        i = str(idioma).lower().strip()
        if i.startswith("en"):
            return "en"
        return "es"

    # ---------------- API Pública ----------------
    def decir(self, texto, interrumpir=True, idioma="es"):
        """Habla `texto`. Si existe en disco suena al instante (0 ms). Si no, lo genera."""
        if not self.disponible or not texto:
            return False

        idioma_norm = self._normalizar_idioma(idioma)
        texto_limpio = re.sub(r"[^\w\s.,!?:'’¿¡/·\-()«»\"“”]", " ", str(texto))
        texto_limpio = re.sub(r"\s+", " ", texto_limpio).strip()
        if not texto_limpio:
            return False

        ruta = obtener_ruta_audio_voz(texto_limpio, idioma_norm)

        with self._lock:
            if interrumpir:
                self._gen_id += 1
                if self._player:
                    self._player.callar()
            gen_id = self._gen_id

        # 1. ¿Existe el archivo pre-generado en disco? -> Reproducción INMEDIATA (0 ms delay)
        if ruta and os.path.isfile(ruta):
            audio = _leer_wav(ruta)
            if audio is not None:
                with self._lock:
                    if gen_id == self._gen_id and self._player:
                        self._player.agregar_chunk(audio)
                return True

        # 2. Si no existe en disco, se sintetiza en segundo plano con Kokoro TTS
        print(f"[VOZ/{idioma_norm}] (Generando) {texto[:70]}")
        self._cola.put((gen_id, texto.strip(), idioma_norm, ruta))
        return True

    def pausar(self):
        """Pausa la reproducción en curso inmediatamente."""
        if self._player:
            self._player.pausar()
            return True
        return False

    def reanudar(self):
        """Reanuda la reproducción desde el punto pausado."""
        if self._player:
            self._player.reanudar()
            return True
        return False

    def callar(self):
        """Detiene de inmediato la voz y descarta lecturas pendientes."""
        with self._lock:
            self._gen_id += 1
            if self._player:
                self._player.callar()
        # Vaciar la cola de tareas pendientes
        try:
            while True:
                self._cola.get_nowait()
        except queue.Empty:
            pass

    def cerrar(self):
        """Cierra el reproductor y termina el hilo de síntesis."""
        self.callar()
        if self._player:
            self._player.cerrar()
            self._player = None
        if self._hilo is not None:
            self._cola.put(None)
            self._hilo = None
