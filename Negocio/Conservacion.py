"""
Conservacion.py — estado de conservación de las aves (categorías de la UICN).

En la base (ave.estadoconservacion) se guarda solo el CÓDIGO ('LC', 'VU', 'EN'…): así el
dato no depende del idioma y la aplicación muestra el nombre en español o en inglés.
El personal lo elige de una lista en el panel (nunca se escribe a mano).

Los colores son los oficiales de la Lista Roja de la UICN.
"""
import unicodedata

# Código -> (nombre en español, nombre en inglés, fondo, texto). En el orden de la lista.
CATEGORIAS = {
    "LC": ("Preocupación menor", "Least Concern", "#60C659", "#0B2E0A"),
    "NT": ("Casi amenazada", "Near Threatened", "#CCE226", "#2B3300"),
    "VU": ("Vulnerable", "Vulnerable", "#F9E814", "#332E00"),
    "EN": ("En peligro", "Endangered", "#FC7F3F", "#3A1400"),
    "CR": ("En peligro crítico", "Critically Endangered", "#D81E05", "#FFFFFF"),
    "EW": ("Extinta en estado silvestre", "Extinct in the Wild", "#542344", "#FFFFFF"),
    "EX": ("Extinta", "Extinct", "#000000", "#FFFFFF"),
    "DD": ("Datos insuficientes", "Data Deficient", "#D1D1C6", "#2B2B26"),
    "NE": ("No evaluada", "Not Evaluated", "#FFFFFF", "#2B2B26"),
    "ND": ("No especificado", "Not specified", "#E6E6E6", "#2B2B26"),   # aún sin dato
}
CODIGOS = tuple(CATEGORIAS)
SIN_DATO = "ND"


def _simple(texto):
    """Minúsculas y sin tildes, para comparar textos escritos de distintas formas."""
    texto = unicodedata.normalize("NFD", str(texto or "").strip().lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


_POR_NOMBRE = {}
for _codigo, (_es, _en, _f, _t) in CATEGORIAS.items():
    _POR_NOMBRE[_simple(_es)] = _POR_NOMBRE[_simple(_en)] = _codigo
    _POR_NOMBRE[_simple(_codigo)] = _codigo
_POR_NOMBRE[_simple("Preocupación Menor")] = "LC"


def normalizar(valor):
    """Código UICN a partir de lo que haya en la base: acepta el código ('LC') o el nombre
    en español o inglés, con o sin tildes ('Preocupación Menor'). Si no lo reconoce: 'ND'."""
    return _POR_NOMBRE.get(_simple(valor), SIN_DATO)


def nombre(codigo, lang="es"):
    """Nombre de la categoría en el idioma pedido."""
    es, en, _, _ = CATEGORIAS.get(codigo, CATEGORIAS[SIN_DATO])
    return es if lang == "es" else en


def colores(codigo):
    """(fondo, texto) de la categoría."""
    _, _, fondo, texto = CATEGORIAS.get(codigo, CATEGORIAS[SIN_DATO])
    return fondo, texto


def opciones(lang="es"):
    """Lista para el desplegable del panel: ["Preocupación menor (LC)", ...]."""
    return [f"{nombre(c, lang)} ({c})" for c in CODIGOS]


def codigo_de_opcion(texto):
    """'Preocupación menor (LC)' -> 'LC'."""
    texto = str(texto or "").strip()
    if texto.endswith(")") and "(" in texto:
        return normalizar(texto[texto.rindex("(") + 1:-1])
    return normalizar(texto)
