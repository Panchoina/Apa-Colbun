# =====================================================================
# Idiomas — textos de la interfaz en español e inglés.
#
# Cada idioma vive en su propio archivo (Idiomas/es.py, Idiomas/en.py) con las
# mismas claves y en el mismo orden, agrupadas por pantalla.
#
# Para agregar un idioma nuevo (por ejemplo portugués):
#   1) copiar Idiomas/es.py como Idiomas/pt.py y traducir los textos,
#   2) agregarlo abajo en TEXTOS y en NOMBRES.
# =====================================================================
from Idiomas.en import EN
from Idiomas.es import ES

# Textos por idioma: TEXTOS["es"]["nav_home"] -> "Inicio"
TEXTOS = {"es": ES, "en": EN}

# Nombre de cada idioma tal como aparece en el selector de Configuración
NOMBRES = {"es": "Español", "en": "English"}

# Idioma con el que abre la aplicación
IDIOMA_INICIAL = "es"


def _revisar_claves():
    """Avisa en consola si a un idioma le falta un texto que el otro sí tiene
    (así un error de tipeo no aparece recién cuando el visitante abre esa pantalla)."""
    base = set(TEXTOS[IDIOMA_INICIAL])
    for lang, textos in TEXTOS.items():
        faltan = base - set(textos)
        sobran = set(textos) - base
        if faltan:
            print(f"[AVISO] Faltan textos en '{lang}': {sorted(faltan)}")
        if sobran:
            print(f"[AVISO] Textos de más en '{lang}' (no están en '{IDIOMA_INICIAL}'): {sorted(sobran)}")


_revisar_claves()


# ---------- Formato de horas según el idioma ----------
# Español usa 24 horas (14:05) e inglés 12 horas (2:05 PM).

def formato_hora(momento, lang):
    """Hora de un datetime: '14:05' en español, '2:05 PM' en inglés."""
    if lang == "es":
        return momento.strftime("%H:%M")
    return momento.strftime("%I:%M %p").lstrip("0")


def formato_hora_redonda(hora, lang):
    """Hora en punto a partir de un número 0-23: '14:00' en español, '2 PM' en inglés."""
    if lang == "es":
        return f"{hora:02d}:00"
    return f"{hora % 12 or 12} {'AM' if hora < 12 else 'PM'}"
