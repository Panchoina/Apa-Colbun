# =====================================================================
# pregenerar_audios.py — genera de una vez los audios de voz (Kokoro TTS).
#
# Conviene correrlo en un PC potente (con GPU NVIDIA es mucho más rápido). Deja todo
# en Style/Voz/; después se copia esa carpeta a los PC del parque y la voz suena al
# instante, sin usar el procesador durante la visita.
#
# Los textos salen de los mismos lugares que usa la interfaz (Idiomas/ y el catálogo de
# aves, con las ediciones del personal si hay conexión a la base), así que los audios
# coinciden exactamente con lo que la app va a decir.
#
# Uso:
#   python pregenerar_audios.py
#   python pregenerar_audios.py --forzar            # vuelve a generar aunque ya existan
#   python pregenerar_audios.py --device cuda       # fuerza la GPU NVIDIA
#   python pregenerar_audios.py --idioma es         # solo español (o 'en')
#   python pregenerar_audios.py --categoria trivia  # solo trivias (o 'aves', 'interfaz')
#   python pregenerar_audios.py --limpiar           # borra los .wav que ya no se usan
#   python pregenerar_audios.py --voz hombre        # solo la voz de hombre (o 'mujer')
#
# Cada voz queda en su carpeta: Style/Voz/mujer/<idioma>/ y Style/Voz/hombre/<idioma>/.
#
# Lo que NO se puede pre-generar entero: la lectura de cada pregunta de la trivia, porque
# las opciones se mezclan al azar. Esas frases las genera Kokoro en el momento (y quedan
# guardadas). Los veredictos y puntajes de la trivia sí se pre-generan.
# =====================================================================
import argparse
import os
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import Idiomas
from Config import CARPETA_VOZ, SELLO_MIN_ACIERTOS, VOCES_NARRADOR, obtener_ruta_audio_voz
from Negocio import Catalogo

REPO_ID = "hexgrad/Kokoro-82M"
CODIGO_KOKORO = {"es": "e", "en": "a"}
PREGUNTAS_POR_RONDA = 5             # igual que Vistas/Trivia.py (_sorteo)
MAX_LETRAS_ETIQUETA = 60            # igual que Vistas/Narracion.py (textos al pasar el mouse)


def _aves(idioma):
    """Nombre, descripción y dato de cada ave, tal como los muestra la app. Intenta leer
    la base (incluye lo que editó el personal); si no hay conexión, usa Catalogo.py."""
    try:
        from Negocio.Aves import cargar_catalogo
        return [(a["id"], a["textos"][idioma]) for a in cargar_catalogo(idioma)]
    except Exception as error:
        print(f"[AVISO] Sin base de datos ({error}): se usan los textos de Catalogo.py")
        aves = []
        for id_ave in sorted(Catalogo.AVES_INFO):
            info = Catalogo.info(id_ave, idioma) or {}
            aves.append((id_ave, {"nombre": info.get("name", ""), "descripcion": info.get("description", ""),
                                  "dato": info.get("fun_fact", "")}))
        return aves


def recolectar_textos(categoria="todas", idioma_filtro="todos", voz_filtro="ambas"):
    """Lista de (idioma, texto, etiqueta, ruta, voz) con todo lo que dice la app, una vez
    por cada voz del narrador."""
    items = []
    for idioma in ("es", "en"):
        if idioma_filtro not in ("todos", idioma):
            continue
        t = Idiomas.TEXTOS[idioma]
        aves = _aves(idioma)

        if categoria in ("todas", "aves"):
            for _, a in aves:
                if not a.get("nombre"):
                    continue
                # "Léemelo" y el anuncio al abrir la ficha (Vistas/Detalle.py y Narracion.py)
                items.append((idioma, f"{a['nombre']}. {a['descripcion']} {t['voz_dato']} {a['dato']}",
                              f"Ficha {a['nombre']}"))
                items.append((idioma, a["nombre"], f"Nombre {a['nombre']}"))
                # Aviso de la cámara en vivo (Vistas/EnVivo.py)
                items.append((idioma, f"{t['voz_nuevo']} {a['nombre']}", f"Avistamiento {a['nombre']}"))

        if categoria in ("todas", "interfaz"):
            # Todos los textos cortos de la interfaz (botones y etiquetas que se leen al
            # pasar el mouse) y los anuncios de cada pantalla
            for clave, valor in t.items():
                if isinstance(valor, str) and valor.strip() and "{" not in valor and (
                        len(valor) <= MAX_LETRAS_ETIQUETA or clave.startswith(("intro_", "voz_", "test_voice"))):
                    items.append((idioma, valor, f"UI {clave}"))

        if categoria in ("todas", "trivia"):
            for id_ave, a in aves:
                for k, q in enumerate((Catalogo.info(id_ave, idioma) or {}).get("trivia", []), 1):
                    items.append((idioma, t["correct"] + q["why"], f"Trivia {a['nombre']} {k} (bien)"))
                    items.append((idioma, t["wrong"] + q["why"], f"Trivia {a['nombre']} {k} (mal)"))
            # Puntaje final (Vistas/Trivia.py: mostrar_resultado)
            total = PREGUNTAS_POR_RONDA
            n_aves = max(1, len(aves))
            for n in range(total + 1):
                mensaje = (t["score_5"] if n == total else
                           t["score_good"] if n >= total - 2 else t["score_low"])
                base = t["voz_puntaje"].format(n=n, total=total) + " " + mensaje
                items.append((idioma, base, f"Puntaje {n}/{total}"))
                if n >= SELLO_MIN_ACIERTOS:          # además ganó un sello nuevo
                    for ganados in range(1, n_aves + 1):
                        items.append((idioma, base + " " + t["voz_sello"].format(n=ganados, total=n_aves),
                                      f"Puntaje {n}/{total} + sello {ganados}/{n_aves}"))
    # Sin repetidos (y una copia por cada voz)
    vistos, unicos = set(), []
    for voz in VOCES_NARRADOR:
        if voz_filtro not in ("ambas", voz):
            continue
        for idioma, texto, etiqueta in items:
            ruta = obtener_ruta_audio_voz(texto, idioma, voz)
            if ruta and ruta not in vistos:
                vistos.add(ruta)
                unicos.append((idioma, texto, f"[{voz}] {etiqueta}", ruta, voz))
    return unicos


def tamano_mb(carpeta):
    total = 0
    for raiz, _, archivos in os.walk(carpeta):
        total += sum(os.path.getsize(os.path.join(raiz, f)) for f in archivos)
    return total / (1024 * 1024)


def limpiar_sobrantes(items):
    """Borra los .wav que no corresponden a ningún texto actual."""
    usados = {os.path.normcase(os.path.abspath(r)) for _, _, _, r, _ in items}
    borrados = 0
    for voz in VOCES_NARRADOR:
        for idioma in ("es", "en"):
            carpeta = os.path.join(CARPETA_VOZ, voz, idioma)
            if not os.path.isdir(carpeta):
                continue
            for f in os.listdir(carpeta):
                ruta = os.path.join(carpeta, f)
                if f.endswith(".wav") and os.path.normcase(os.path.abspath(ruta)) not in usados:
                    os.remove(ruta)
                    borrados += 1
    print(f"[OK] Se borraron {borrados} audios que ya no se usan.")


def main(args):
    print("=" * 70)
    print("  PRE-GENERADOR DE VOCES KOKORO TTS — PARQUE ANGOSTURA")
    print("=" * 70)
    items = recolectar_textos(args.categoria, args.idioma, args.voz)
    if args.limpiar:
        if args.categoria != "todas" or args.idioma != "todos" or args.voz != "ambas":
            print("[ERROR] --limpiar solo se puede usar sin --categoria, --idioma ni --voz.")
            return
        limpiar_sobrantes(items)
    pendientes = [it for it in items if args.forzar or not os.path.isfile(it[3])]
    print(f"  * Textos de la app:        {len(items)}")
    print(f"  * Ya generados:            {len(items) - len(pendientes)}")
    print(f"  * Por generar:             {len(pendientes)}")
    if not pendientes:
        print(f"\n[OK] Todo listo en Style/Voz ({tamano_mb(CARPETA_VOZ):.1f} MB).")
        return

    try:
        import torch
        cuda = torch.cuda.is_available()
    except ImportError:
        print("[ERROR] Falta PyTorch. Ejecuta: pip install kokoro")
        return
    device = "cuda" if args.device == "cuda" or (args.device == "auto" and cuda) else "cpu"
    if device == "cuda" and not cuda:
        print("[AVISO] Se pidió CUDA pero no hay GPU NVIDIA disponible: se usa la CPU.")
        device = "cpu"
    print(f"[INFO] Generando en {'GPU: ' + torch.cuda.get_device_name(0) if device == 'cuda' else 'CPU'}")

    print("[INFO] Cargando Kokoro-82M…")
    try:
        from kokoro import KPipeline
        from Componentes.Narrador import guardar_wav, limpiar_texto
        es = KPipeline(lang_code=CODIGO_KOKORO["es"], repo_id=REPO_ID, device=device)
        en = KPipeline(lang_code=CODIGO_KOKORO["en"], repo_id=REPO_ID, model=es.model, device=device)
        for voces in VOCES_NARRADOR.values():
            es.load_voice(voces["es"])
            en.load_voice(voces["en"])
    except Exception as error:
        print(f"[ERROR] No se pudo cargar Kokoro TTS: {error}")
        return
    pipelines = {"es": es, "en": en}
    import numpy as np

    inicio, errores = time.time(), 0
    for i, (idioma, texto, etiqueta, ruta, voz) in enumerate(pendientes, 1):
        t0 = time.time()
        try:
            nombre_voz = VOCES_NARRADOR[voz][idioma]
            trozos = [r.output.audio for r in pipelines[idioma](limpiar_texto(texto), voice=nombre_voz, speed=1.0)
                      if r.output is not None and r.output.audio is not None]
            if not trozos:
                raise RuntimeError("Kokoro no devolvió audio")
            guardar_wav(ruta, np.concatenate([t.cpu().numpy() if hasattr(t, "cpu") else np.asarray(t)
                                              for t in trozos]))
            restante = (time.time() - inicio) / i * (len(pendientes) - i)
            print(f"[{i:4d}/{len(pendientes)}] ✔ {etiqueta[:40]:<40} {time.time() - t0:5.2f}s"
                  f"  faltan ~{int(restante // 60):02d}:{int(restante % 60):02d}")
        except Exception as error:
            errores += 1
            print(f"[{i:4d}/{len(pendientes)}] ✖ {etiqueta}: {error}")

    minutos, segundos = divmod(int(time.time() - inicio), 60)
    print("=" * 70)
    print(f"  Generados: {len(pendientes) - errores}   Errores: {errores}   Tiempo: {minutos}m {segundos}s")
    print(f"  Style/Voz ocupa {tamano_mb(CARPETA_VOZ):.1f} MB  ({CARPETA_VOZ})")
    print("  Copia la carpeta Style/Voz a los PC del parque y la voz sonará al instante.")
    print("=" * 70)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Pre-genera los audios de voz (Kokoro TTS).")
    p.add_argument("--device", choices=["auto", "cuda", "cpu"], default="auto")
    p.add_argument("--idioma", choices=["todos", "es", "en"], default="todos")
    p.add_argument("--voz", choices=["ambas", "mujer", "hombre"], default="ambas")
    p.add_argument("--categoria", choices=["todas", "aves", "interfaz", "trivia"], default="todas")
    p.add_argument("--forzar", action="store_true", help="vuelve a generar aunque ya existan")
    p.add_argument("--limpiar", action="store_true", help="borra los audios que ya no se usan")
    main(p.parse_args())
