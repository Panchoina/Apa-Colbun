"""
Traductor.py — traducción automática sin internet (Argos Translate).

Solo se usa en el panel de administrador: el personal escribe en español, aprieta
"Traducir" y revisa el inglés antes de guardar. Las traducciones quedan guardadas en
PostgreSQL, así que los demás PC no necesitan tener Argos instalado.

Instalación (una sola vez, con internet):
    pip install argostranslate
    python -m Negocio.Traductor          # descarga los modelos es→en y en→es (~170 MB)

Nota: se usan los modelos versión 1.0. El es→en 1.9 del índice oficial produce texto
sin sentido con argostranslate 1.11, por eso se descargan por URL fija.
"""
import importlib.util
import os
import tempfile
import threading
import urllib.request

MODELOS = {
    ("es", "en"): "https://argos-net.com/v1/translate-es_en-1_0.argosmodel",
    ("en", "es"): "https://argos-net.com/v1/translate-en_es-1_0.argosmodel",
}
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


def instalar_modelos():
    """Descarga e instala los modelos (requiere internet, solo una vez)."""
    if not instalado():
        raise RuntimeError("Primero: pip install argostranslate")
    _cargar()
    for (origen, destino), url in MODELOS.items():
        for p in _paquetes.get_installed_packages():
            if p.from_code == origen and p.to_code == destino:
                if p.package_version == "1.0":
                    break
                _paquetes.uninstall(p)
        else:
            print(f"Descargando modelo {origen} → {destino}…")
            destino_archivo = os.path.join(tempfile.mkdtemp(), f"{origen}_{destino}.argosmodel")
            urllib.request.urlretrieve(url, destino_archivo)
            _paquetes.install_from_path(destino_archivo)
            os.remove(destino_archivo)
            continue
        print(f"Modelo {origen} → {destino} ya instalado.")


if __name__ == "__main__":
    instalar_modelos()
    print(traducir("La mayor ave acuática de Sudamérica."))
