# =====================================================================
# pregenerar_audios.py — Herramienta de pre-generación masiva de voces con Kokoro TTS.
#
# Diseñado para ejecutarse en un PC con mayor potencia (GPU NVIDIA o CPU potente)
# para generar TODOS los audios del proyecto en español e inglés y dejarlos listos
# en la carpeta Style/Voz/.
#
# Luego, simplemente se copia la carpeta Style/Voz/ a los computadores del parque
# (vía pendrive, red local o git), logrando que los kioscos funcionen con:
#   * Latencia 0 ms (reproducción instantánea al tocar la pantalla)
#   * 0% de uso de CPU durante la visita
#   * 100% de la calidad de voz humana de Kokoro TTS
#
# Uso básico:
#   python pregenerar_audios.py
#
# Opciones avanzadas:
#   python pregenerar_audios.py --forzar            # Sobrescribe archivos existentes
#   python pregenerar_audios.py --device cuda       # Fuerza el uso de GPU NVIDIA
#   python pregenerar_audios.py --idioma es         # Solo genera español (o 'en')
#   python pregenerar_audios.py --categoria trivia  # Genera solo trivias (o 'aves', 'interfaz')
# =====================================================================
import argparse
import os
import re
import sys
import time
import warnings
import wave
import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)
warnings.filterwarnings("ignore", category=FutureWarning)

# Asegurar importación de módulos del proyecto
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from Config import CARPETA_VOZ, obtener_ruta_audio_voz
from Negocio.Catalogo import AVES_ES, AVES_INFO

REPO_ID = "hexgrad/Kokoro-82M"
VOCES = {
    "es": "ef_dora",    # Voz en español
    "en": "af_heart"    # Voz en inglés
}


def guardar_wav(ruta, audio_array, sample_rate=24000):
    """Guarda el audio sintetizado como archivo .wav PCM 16-bit mono."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if hasattr(audio_array, "cpu"):
        arr = audio_array.cpu().numpy()
    else:
        arr = np.asarray(audio_array)

    arr = arr.flatten().astype(np.float32)
    int16_data = (np.clip(arr, -1.0, 1.0) * 32767.0).astype(np.int16)

    with wave.open(ruta, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)      # 16-bit
        wf.setframerate(sample_rate)
        wf.writeframes(int16_data.tobytes())


def recolectar_todos_los_textos(categoria_filtro="todas", idioma_filtro="todos"):
    """Extrae todos los textos del sistema categorizados."""
    items = []

    # -------------------------------------------------------------
    # 1. CATÁLOGO DE AVES (Fichas completas, nombres, hábitat, dieta)
    # -------------------------------------------------------------
    if categoria_filtro in ("todas", "aves"):
        for id_ave in sorted(AVES_ES.keys()):
            es = AVES_ES[id_ave]
            en = AVES_INFO.get(id_ave, {})

            # --- Español ---
            if idioma_filtro in ("todos", "es"):
                nom_es = es["name"]
                desc_es = es["description"]
                dato_es = es["fun_fact"]

                # Lectura de ficha (versión "¿Sabías que?" usada por la app)
                ficha_sq_es = f"{nom_es}. {desc_es} ¿Sabías que? {dato_es}"
                items.append(("es", ficha_sq_es, f"Ficha {nom_es} (¿Sabías que?)", "aves"))

                # Lectura de ficha (versión "Dato curioso:")
                ficha_dc_es = f"{nom_es}. {desc_es} Dato curioso: {dato_es}"
                items.append(("es", ficha_dc_es, f"Ficha {nom_es} (Dato curioso)", "aves"))

                # Nombre solo
                items.append(("es", nom_es, f"Nombre {nom_es}", "aves"))

            # --- Inglés ---
            if idioma_filtro in ("todos", "en"):
                nom_en = en.get("name", nom_es)
                desc_en = en.get("description", desc_es)
                dato_en = en.get("fun_fact", dato_es)

                # Lectura de ficha (versión "Did you know?" usada por la app)
                ficha_dyk_en = f"{nom_en}. {desc_en} Did you know? {dato_en}"
                items.append(("en", ficha_dyk_en, f"Card {nom_en} (Did you know?)", "aves"))

                # Lectura de ficha (versión "Fun fact:")
                ficha_ff_en = f"{nom_en}. {desc_en} Fun fact: {dato_en}"
                items.append(("en", ficha_ff_en, f"Card {nom_en} (Fun fact)", "aves"))

                # Nombre solo
                items.append(("en", nom_en, f"Name {nom_en}", "aves"))

    # -------------------------------------------------------------
    # 2. INTERFAZ Y NAVEGACIÓN (Botones, anuncios de pantalla)
    # -------------------------------------------------------------
    if categoria_filtro in ("todas", "interfaz"):
        frases_ui = {
            "es": [
                "Inicio. Toca un ave para conocerla.",
                "Cámara en vivo. Los nuevos avistamientos aparecerán aquí.",
                "Configuración.",
                "Configuración del sistema y preferencias del visitante.",
                "Inicio", "Cámara en vivo", "Aves de hoy", "Configuración",
                "Nuevo visitante", "Léemelo", "Pausar lectura", "Reanudar lectura",
                "Jugar Trivia", "Volver", "Sonido del ave", "Voz activada.",
                "Voz desactivada.", "Español", "Inglés", "Test de voz",
                "Subtítulos de sonido", "Restablecer valores", "Zona del personal",
                "Cerrar", "Pantalla completa", "Alto contraste", "Tamaño de texto",
                "Dato curioso:", "¿Sabías que?", "Siguiente", "Ver puntaje",
                "¡Ganaste un nuevo sello para tu pasaporte!"
            ],
            "en": [
                "Home. Tap a bird to learn about it.",
                "Live camera. New sightings will pop up here.",
                "Settings.",
                "System settings and visitor preferences.",
                "Home", "Live camera", "Birds of today", "Settings",
                "New visitor", "Read aloud", "Pause reading", "Resume reading",
                "Play Trivia", "Back", "Bird sound", "Voice on.",
                "Voice off.", "Spanish", "English", "Test the voice",
                "Sound captions", "Reset to defaults", "Staff area",
                "Close", "Fullscreen", "High contrast", "Text size",
                "Fun fact:", "Did you know?", "Next", "See score",
                "You earned a new stamp for your passport!"
            ]
        }

        for idioma in ("es", "en"):
            if idioma_filtro in ("todos", idioma):
                for frase in frases_ui[idioma]:
                    items.append((idioma, frase, f"UI [{idioma}] '{frase[:28]}'", "interfaz"))

    # -------------------------------------------------------------
    # 3. TRIVIAS COMPLETAS (Preguntas, alternativas, explicaciones)
    # -------------------------------------------------------------
    if categoria_filtro in ("todas", "trivia"):
        # --- Trivias en Español ---
        if idioma_filtro in ("todos", "es"):
            for id_ave, es_data in AVES_ES.items():
                nom = es_data["name"]
                trivias = es_data.get("trivia", [])
                for i, t in enumerate(trivias, 1):
                    # Pregunta + alternativas A, B, C
                    q_text, opts, why = t
                    letras = ["A", "B", "C"]
                    opciones_str = " ".join(f"{letras[k]}. {o}." for k, o in enumerate(opts))
                    texto_pregunta = f"Pregunta {i}. {q_text} {opciones_str}"
                    items.append(("es", texto_pregunta, f"Trivia {nom} P{i}", "trivia"))

                    # Explicación correcta
                    resp_ok = f"¡Correcto! {why}"
                    items.append(("es", resp_ok, f"Trivia {nom} P{i} (Correcto)", "trivia"))

                    # Explicación incorrecta
                    resp_bad = f"No es esa. {why}"
                    items.append(("es", resp_bad, f"Trivia {nom} P{i} (Incorrecto)", "trivia"))

            # Puntajes de trivia en español
            items.append(("es", "¡Excelente! Te sabes todo sobre las aves.", "Puntaje 5/5", "trivia"))
            items.append(("es", "¡Muy bien! Conoces bastante sobre estas aves.", "Puntaje 3-4", "trivia"))
            items.append(("es", "¡Buen intento! Vuelve a intentarlo para ganar el sello.", "Puntaje bajo", "trivia"))

        # --- Trivias en Inglés ---
        if idioma_filtro in ("todos", "en"):
            for id_ave, en_data in AVES_INFO.items():
                nom = en_data.get("name", f"Bird {id_ave}")
                trivias = en_data.get("trivia", [])
                for i, t in enumerate(trivias, 1):
                    q_text = t["q"]
                    opts = t["options"]
                    why = t["why"]
                    letras = ["A", "B", "C"]
                    opciones_str = " ".join(f"{letras[k]}. {o}." for k, o in enumerate(opts))
                    texto_pregunta = f"Question {i}. {q_text} {opciones_str}"
                    items.append(("en", texto_pregunta, f"Trivia {nom} Q{i}", "trivia"))

                    # Explicación correcta
                    resp_ok = f"Correct! {why}"
                    items.append(("en", resp_ok, f"Trivia {nom} Q{i} (Correct)", "trivia"))

                    # Explicación incorrecta
                    resp_bad = f"Not quite. {why}"
                    items.append(("en", resp_bad, f"Trivia {nom} Q{i} (Wrong)", "trivia"))

            # Puntajes de trivia en inglés
            items.append(("en", "Outstanding! You know everything about the birds.", "Score 5/5", "trivia"))
            items.append(("en", "Well done! You know a lot about these birds.", "Score 3-4", "trivia"))
            items.append(("en", "Good try! Try again to earn the stamp.", "Score low", "trivia"))

    return items


def calcular_tamano_carpeta(carpeta):
    """Devuelve el tamaño total de la carpeta en megabytes."""
    total = 0
    if not os.path.exists(carpeta):
        return 0.0
    for root, dirs, files in os.walk(carpeta):
        for f in files:
            fp = os.path.join(root, f)
            total += os.path.getsize(fp)
    return total / (1024 * 1024)


def ejecutar_pregeneracion(args):
    print("=" * 70)
    print("  PRE-GENERADOR DE VOCES KOKORO TTS — PARQUE ANGOSTURA")
    print("=" * 70)

    # 1. Comprobar PyTorch y aceleración por hardware
    try:
        import torch
        cuda_disponible = torch.cuda.is_available()
    except ImportError:
        print("[ERROR] PyTorch no está instalado. Ejecuta: pip install torch")
        return

    # Selección de dispositivo (GPU / CPU)
    if args.device == "cuda" or (args.device == "auto" and cuda_disponible):
        if not cuda_disponible:
            print("[AVISO] CUDA solicitado pero no disponible. Cambiando a CPU.")
            device = "cpu"
        else:
            device = "cuda"
            nombre_gpu = torch.cuda.get_device_name(0)
            print(f"[OK] Aceleración GPU activada: {nombre_gpu}")
    else:
        device = "cpu"
        num_cpus = os.cpu_count() or 4
        print(f"[INFO] Ejecutando en CPU ({num_cpus} núcleos disponibles).")

    # 2. Recolectar textos
    print("\n[INFO] Recolectando catálogo de aves, pantallas y trivias...")
    items = recolectar_todos_los_textos(categoria_filtro=args.categoria, idioma_filtro=args.idioma)

    # Filtrar según si ya existen en disco
    pendientes = []
    for idioma, texto, etiqueta, categoria in items:
        ruta = obtener_ruta_audio_voz(texto, idioma)
        if args.forzar or not os.path.isfile(ruta):
            pendientes.append((idioma, texto, etiqueta, categoria, ruta))

    total = len(pendientes)
    total_general = len(items)
    ya_existentes = total_general - total

    print(f"  * Total de textos catalogados:  {total_general}")
    print(f"  * Ya generados en disco:       {ya_existentes}")
    print(f"  * Pendientes por generar:      {total}")

    if total == 0:
        print("\n[✔] ¡Todos los audios ya están generados en Style/Voz/! Nada pendiente.")
        print(f"    Espacio ocupado en disco: {calcular_tamano_carpeta(CARPETA_VOZ):.1f} MB")
        return

    # 3. Cargar Kokoro TTS
    print("\n[INFO] Cargando modelo Kokoro-82M...")
    t_carga = time.time()
    try:
        from kokoro import KPipeline
        p_es = KPipeline(lang_code="e", repo_id=REPO_ID, device=device)
        p_en = KPipeline(lang_code="a", repo_id=REPO_ID, model=p_es.model, device=device)
        p_es.load_voice(VOCES["es"])
        p_en.load_voice(VOCES["en"])
        print(f"[OK] Modelo cargado en {time.time() - t_carga:.2f} s.")
    except Exception as error:
        print(f"[ERROR] No se pudo cargar Kokoro TTS: {error}")
        return

    pipelines = {"es": p_es, "en": p_en}

    # 4. Proceso de síntesis
    print("\n" + "-" * 70)
    print(f"  Iniciando generación de {total} audios...")
    print("-" * 70)

    t_inicio = time.time()
    errores = 0

    for idx, (idioma, texto, etiqueta, categoria, ruta) in enumerate(pendientes, 1):
        t0 = time.time()
        try:
            pipe = pipelines[idioma]
            voz = VOCES[idioma]
            chunks = []

            for res in pipe(texto, voice=voz, speed=1.0):
                if res.output is not None and res.output.audio is not None:
                    chunks.append(res.output.audio)

            if chunks:
                if len(chunks) == 1:
                    audio_final = chunks[0]
                else:
                    audio_final = np.concatenate([
                        c.cpu().numpy() if hasattr(c, "cpu") else np.asarray(c) for c in chunks
                    ])
                guardar_wav(ruta, audio_final)
                dt = time.time() - t0

                # Estimación de tiempo restante (ETA)
                transcurrido = time.time() - t_inicio
                promedio = transcurrido / idx
                restante = promedio * (total - idx)
                min_rest, seg_rest = divmod(int(restante), 60)

                porcentaje = (idx / total) * 100.0
                print(f"[{idx:3d}/{total:3d}] ({porcentaje:5.1f}%) ✔ {etiqueta:<36} [{dt:.2f}s] ETA: {min_rest:02d}:{seg_rest:02d}")
            else:
                print(f"[{idx:3d}/{total:3d}] ⚠ Sin audio generado: {etiqueta}")
                errores += 1
        except Exception as err:
            print(f"[{idx:3d}/{total:3d}] ✖ Error en '{etiqueta}': {err}")
            errores += 1

    tiempo_total = time.time() - t_inicio
    min_tot, seg_tot = divmod(int(tiempo_total), 60)
    mb_total = calcular_tamano_carpeta(CARPETA_VOZ)

    print("\n" + "=" * 70)
    print("  ¡PRE-GENERACIÓN DE AUDIOS COMPLETADA!")
    print("=" * 70)
    print(f"  * Audios generados exitosamente: {total - errores}")
    print(f"  * Errores:                       {errores}")
    print(f"  * Tiempo total de procesamiento: {min_tot}m {seg_tot}s")
    print(f"  * Tamaño total de Style/Voz/:    {mb_total:.2f} MB")
    print(f"  * Ubicación:                     {CARPETA_VOZ}")
    print("=" * 70)
    print("\nPASOS SIGUIENTES PARA LLEVAR LOS AUDIOS AL PARQUE:")
    print("  1. Copia la carpeta 'Style/Voz' completa a un pendrive (o haz git commit y push).")
    print("  2. En el computador del parque, pega la carpeta en 'Style/Voz'.")
    print("  3. ¡Listo! La aplicación reproducirá todos los audios al instante (0 ms delay).")
    print("=" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pre-generador masivo de audios Kokoro TTS para Parque Angostura.")
    parser.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto",
                        help="Dispositivo para procesar el modelo: 'cuda' (GPU NVIDIA) o 'cpu'. Por defecto: auto.")
    parser.add_argument("--idioma", choices=["todos", "es", "en"], default="todos",
                        help="Idioma a generar: 'todos', 'es' (español) o 'en' (inglés).")
    parser.add_argument("--categoria", choices=["todas", "aves", "interfaz", "trivia"], default="todas",
                        help="Categoría a generar: 'todas', 'aves', 'interfaz' o 'trivia'.")
    parser.add_argument("--forzar", action="store_true",
                        help="Sobrescribe los audios aunque ya existan en disco.")
    
    args = parser.parse_args()
    ejecutar_pregeneracion(args)
