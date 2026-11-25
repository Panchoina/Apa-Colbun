"""
Traductor.py — traducción automática sin internet (Argos Translate).

Solo se usa en el panel de administrador: el personal escribe en español, aprieta
"Traducir" y revisa el inglés antes de guardar. Las traducciones quedan guardadas en
PostgreSQL, así que los demás PC no necesitan tener Argos instalado.

Instalación (una sola vez, con internet):
    pip install argostranslate
    python -m Negocio.Traductor          # descarga los modelos es→en y en→es (~170 MB)

Si la descarga falla (por ejemplo, error 403), bajar los dos archivos con el navegador
(las direcciones están en MODELOS) e instalarlos así:
    python -m Negocio.Traductor translate-es_en-1_0.argosmodel translate-en_es-1_0.argosmodel

Nota: se usan los modelos versión 1.0. El es→en 1.9 del índice oficial produce texto
sin sentido con argostranslate 1.11, por eso se descargan por URL fija.
"""
import importlib.util
import os
import tempfile
import threading
import urllib.request

# Cada modelo con dos direcciones: si la primera falla se prueba la segunda (espejo)
MODELOS = {
    ("es", "en"): ["https://argos-net.com/v1/translate-es_en-1_0.argosmodel",
                   "https://pub-dbae765fb25a4114aac1c88b90e94178.r2.dev/v1/translate-es_en-1_0.argosmodel"],
    ("en", "es"): ["https://argos-net.com/v1/translate-en_es-1_0.argosmodel",
                   "https://pub-dbae765fb25a4114aac1c88b90e94178.r2.dev/v1/translate-en_es-1_0.argosmodel"],
}
# Algunos servidores rechazan (403) las descargas que se presentan como Python
_CABECERAS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                            "(KHTML, like Gecko) Chrome/130.0 Safari/537.36 argostranslate"}
_lock = threading.Lock()   # Argos no se debe usar desde dos hilos a la vez
_paquetes = _traductor = None


def _cargar():
    """Importa Argos solo cuando se necesita: tarda ~5 s y así no retrasa el inicio de la app."""
    global _paquetes, _traductor
    if _traductor is None:
        import argostranslate.package as paquetes
        import argostranslate.translate as traductor
        _paquetes, _traductor = paquetes, traductor


def instalado():
    """True si la librería argostranslate está instalada (comprobación instantánea)."""
    return importlib.util.find_spec("argostranslate") is not None


def _carpeta_modelo(origen, destino):
    base = os.environ.get("ARGOS_PACKAGES_DIR") or os.path.join(
        os.path.expanduser("~"), ".local", "share", "argos-translate", "packages")
    if not os.path.isdir(base):
        return False
    return any(n.replace("translate-", "").startswith(f"{origen}_{destino}") for n in os.listdir(base))


def disponible(origen="es", destino="en"):
    """True si Argos está instalado y tiene el modelo origen→destino (sin importarlo)."""
    return instalado() and _carpeta_modelo(origen, destino)


def traducir(texto, origen="es", destino="en"):
    """Traduce manteniendo los saltos de párrafo. La primera vez tarda unos segundos
    (carga el modelo); después es casi inmediato. Llamar desde un hilo aparte."""
    texto = (texto or "").strip()
    if not texto:
        return ""
    if not disponible(origen, destino):
        raise RuntimeError("El traductor no está instalado (ver Negocio/Traductor.py)")
    with _lock:
        _cargar()
        parrafos = texto.split("\n")
        return "\n".join(_traductor.translate(p, origen, destino) if p.strip() else ""
                         for p in parrafos)


def _descargar(urls, destino_archivo):
    """Prueba cada dirección hasta que una funcione. Lanza RuntimeError si fallan todas."""
    errores = []
    for url in urls:
        try:
            peticion = urllib.request.Request(url, headers=_CABECERAS)
            with urllib.request.urlopen(peticion, timeout=60) as respuesta, \
                    open(destino_archivo, "wb") as archivo:
                total = int(respuesta.headers.get("Content-Length") or 0)
                bajado = 0
                while True:
                    bloque = respuesta.read(1 << 20)
                    if not bloque:
                        break
                    archivo.write(bloque)
                    bajado += len(bloque)
                    if total:
                        print(f"\r   {bajado * 100 // total:3d} %  ({bajado >> 20} de {total >> 20} MB)",
                              end="", flush=True)
            print()
            return
        except Exception as error:
            print(f"   No se pudo desde {url.split('/')[2]}: {error}")
            errores.append(error)
    raise RuntimeError(
        "No se pudo descargar el modelo desde ninguna dirección.\n"
        "Descárgalo con el navegador desde:\n   " + "\n   ".join(urls) +
        "\ny después instálalo con:\n"
        "   python -m Negocio.Traductor <archivo1.argosmodel> <archivo2.argosmodel>")


def instalar_desde_archivos(rutas):
    """Instala modelos ya descargados (por ejemplo, con el navegador)."""
    if not instalado():
        raise RuntimeError("Primero: pip install argostranslate")
    _cargar()
    for ruta in rutas:
        if not os.path.isfile(ruta):
            raise RuntimeError(f"No existe el archivo: {ruta}")
        print(f"Instalando {os.path.basename(ruta)}…")
        _paquetes.install_from_path(ruta)
    for p in _paquetes.get_installed_packages():
        if (p.from_code, p.to_code) in MODELOS and p.package_version != "1.0":
            print(f"[AVISO] El modelo {p.from_code} → {p.to_code} es la versión {p.package_version}: "
                  "se recomienda la 1.0 (las otras pueden traducir mal).")


def instalar_modelos():
    """Descarga e instala los modelos (requiere internet, solo una vez)."""
    if not instalado():
        raise RuntimeError("Primero: pip install argostranslate")
    _cargar()
    for (origen, destino), urls in MODELOS.items():
        for p in _paquetes.get_installed_packages():
            if p.from_code == origen and p.to_code == destino:
                if p.package_version == "1.0":
                    break
                _paquetes.uninstall(p)
        else:
            print(f"Descargando modelo {origen} → {destino}…")
            destino_archivo = os.path.join(tempfile.mkdtemp(), f"{origen}_{destino}.argosmodel")
            _descargar(urls, destino_archivo)
            _paquetes.install_from_path(destino_archivo)
            os.remove(destino_archivo)
            continue
        print(f"Modelo {origen} → {destino} ya instalado.")


if __name__ == "__main__":
    import sys
    try:
        if len(sys.argv) > 1:                       # archivos bajados con el navegador
            instalar_desde_archivos(sys.argv[1:])
        else:
            instalar_modelos()
        print("Prueba:", traducir("La mayor ave acuática de Sudamérica."))
    except RuntimeError as error:
        print(f"\n[ERROR] {error}")
        sys.exit(1)
