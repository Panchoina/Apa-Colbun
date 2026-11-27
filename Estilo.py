"""
Estilo.py — "hoja de estilos" de la aplicación, según el Manual de Marca Colbún.

Colores de marca:  azul #00B2E6 · verde #8BBB2F · naranja #FF8031 · gris #706F6F
Secundarios:       amarillo #FFCD00 · azul oscuro #3662B2
Fondos degradados: lineales a 45° (azul #00ABD2 → #1E70B6, entre otros)
Tipografía:        Montserrat (títulos en Extra Bold). Si no está instalada se usa
                   Segoe UI. Para usar Montserrat sin instalarla, copia sus .ttf
                   en la carpeta Style/Fonts (se cargan solos en Windows).

Tkinter no usa CSS: toda la apariencia está aquí. Para cambiar un color o una
fuente de toda la app basta con editar este archivo.
"""
import os
import sys
import tkinter.font as tkfont

from PIL import Image

# ---------- Colores de marca ----------
AZUL = "#00B2E6"
VERDE = "#8BBB2F"
NARANJA = "#FF8031"
GRIS = "#706F6F"
AMARILLO = "#FFCD00"
AZUL_OSCURO = "#3662B2"

# Claves en MAYÚSCULA: las usan los widgets tk de la interfaz.
#   ACCENT   = botones y elementos activos (azul de la marca con buen contraste)
#   CTA      = botón de acción principal (naranja)
#   OK / BAD = respuesta correcta / incorrecta
#   C1-C3    = colores decorativos (franja y tarjetas)
# "colores" alimenta los widgets ttk (barras, interruptores, campos de texto).
PALETAS = {
    "normal": dict(
        theme="colbun_claro", fallback="litera", tipo="light",
        BG="#F4F7F9", SURFACE="#FFFFFF", HOVER="#E8F5FA", PLACEHOLDER="#E3EAEE",
        BORDER="#D5DEE4", ACCENT="#1E70B6", ON_ACCENT="#FFFFFF",
        CTA="#FF8031", ON_CTA="#2B2F33", TEXT="#2B2F33", MUTED="#5F6468",
        OK="#8BBB2F", ON_OK="#1E2B0B", BAD="#E43B28", ON_BAD="#FFFFFF",
        HERO_A="#00ABD2", HERO_B="#1E70B6", C1=AZUL, C2=VERDE, C3=NARANJA,
        VIDEO="#0B0F14",
        # Diseño Canva: menú azul oscuro, títulos azules y tarjeta amarilla "¿Sabías que?"
        NAV="#0F3E73", NAV_TXT="#FFFFFF", NAV_ACT="#2A86D8", TITULO="#123E73",
        TIP_BG="#FFF6CC", TIP_BORDE="#FFCD00", PANEL="#FFFFFF",
        # Panel del personal: gris grafito (distinto del azul del visitante) + acento naranja
        ADM_NAV="#141B24", ADM_SIDE="#1B2430", ADM_SIDE_ACT="#2A3644", ADM_TXT="#E6EDF3",
        ADM_SUB="#8FA0B2", ADM_ACENTO="#FF8031", ADM_AVISO="#FFF1E6", ADM_AVISO_TXT="#9A4A12",
        colores=dict(primary="#1E70B6", secondary="#706F6F", success="#00953A",
                     info="#00ABD2", warning="#F6AA16", danger="#E43B28",
                     light="#E8F5FA", dark="#2B2F33", bg="#F4F7F9", fg="#2B2F33",
                     selectbg="#1E70B6", selectfg="#FFFFFF", border="#D5DEE4",
                     inputfg="#2B2F33", inputbg="#FFFFFF", active="#E8F5FA")),
    "oscuro": dict(
        theme="colbun_oscuro", fallback="darkly", tipo="dark",
        BG="#0F1B26", SURFACE="#172433", HOVER="#1F3246", PLACEHOLDER="#223347",
        BORDER="#2C4258", ACCENT="#00B2E6", ON_ACCENT="#04202B",
        CTA="#FF8031", ON_CTA="#1A1A1A", TEXT="#EAF2F7", MUTED="#A3B5C2",
        OK="#8BBB2F", ON_OK="#14200A", BAD="#E43B28", ON_BAD="#FFFFFF",
        HERO_A="#1E70B6", HERO_B="#123F73", C1=AZUL, C2=VERDE, C3=NARANJA,
        VIDEO="#05080B",
        NAV="#0A1622", NAV_TXT="#EAF2F7", NAV_ACT="#1E70B6", TITULO="#EAF2F7",
        TIP_BG="#3A3216", TIP_BORDE="#FFCD00", PANEL="#172433",
        ADM_NAV="#070B10", ADM_SIDE="#0C1219", ADM_SIDE_ACT="#1A2430", ADM_TXT="#E6EDF3",
        ADM_SUB="#8FA0B2", ADM_ACENTO="#FF8031", ADM_AVISO="#3A2414", ADM_AVISO_TXT="#FFC79E",
        colores=dict(primary="#00B2E6", secondary="#8A9BA8", success="#8BBB2F",
                     info="#00ABD2", warning="#F6AA16", danger="#E43B28",
                     light="#EAF2F7", dark="#0A121A", bg="#0F1B26", fg="#EAF2F7",
                     selectbg="#00B2E6", selectfg="#04202B", border="#2C4258",
                     inputfg="#EAF2F7", inputbg="#172433", active="#1F3246")),
    "contraste": dict(
        theme="colbun_contraste", fallback="darkly", tipo="dark",
        BG="#000000", SURFACE="#0A0A0A", HOVER="#1E1E1E", PLACEHOLDER="#222222",
        BORDER="#FFFFFF", ACCENT="#FFD400", ON_ACCENT="#000000",
        CTA="#FFD400", ON_CTA="#000000", TEXT="#FFFFFF", MUTED="#E6E6E6",
        OK="#00E676", ON_OK="#000000", BAD="#FF5252", ON_BAD="#000000",
        HERO_A="#000000", HERO_B="#1A1A1A", C1="#FFD400", C2="#00E676", C3="#40C4FF",
        VIDEO="#000000",
        NAV="#000000", NAV_TXT="#FFFFFF", NAV_ACT="#FFD400", TITULO="#FFFFFF",
        TIP_BG="#000000", TIP_BORDE="#FFD400", PANEL="#0A0A0A",
        ADM_NAV="#000000", ADM_SIDE="#000000", ADM_SIDE_ACT="#1E1E1E", ADM_TXT="#FFFFFF",
        ADM_SUB="#E6E6E6", ADM_ACENTO="#FFD400", ADM_AVISO="#000000", ADM_AVISO_TXT="#FFD400",
        colores=dict(primary="#FFD400", secondary="#BBBBBB", success="#00E676",
                     info="#40C4FF", warning="#FFD400", danger="#FF5252",
                     light="#FFFFFF", dark="#000000", bg="#000000", fg="#FFFFFF",
                     selectbg="#FFD400", selectfg="#000000", border="#FFFFFF",
                     inputfg="#FFFFFF", inputbg="#0A0A0A", active="#1E1E1E")),
}


# ---------- Temas de ttkbootstrap ----------
def registrar_temas(style):
    """Registra las paletas como temas de ttkbootstrap para que sus widgets
    (barras, interruptores, campos) usen los colores de la marca.
    Devuelve {clave_paleta: nombre_de_tema_a_usar}."""
    nombres = {}
    try:
        from ttkbootstrap.style import ThemeDefinition
    except Exception:
        ThemeDefinition = None
    for clave, p in PALETAS.items():
        try:
            style.register_theme(ThemeDefinition(p["theme"], p["colores"], p["tipo"]))
            nombres[clave] = p["theme"]
        except Exception as error:
            print(f"[AVISO] No se pudo registrar el tema {p['theme']}: {error}")
            nombres[clave] = p["fallback"]
    return nombres


# ---------- Fuentes ----------
def cargar_fuentes(carpeta):
    """Windows: carga los .ttf/.otf de Style/Fonts solo para esta aplicación."""
    if sys.platform != "win32" or not os.path.isdir(carpeta):
        return
    try:
        import ctypes
        for archivo in os.listdir(carpeta):
            if archivo.lower().endswith((".ttf", ".otf")):
                ctypes.windll.gdi32.AddFontResourceExW(os.path.join(carpeta, archivo), 0x10, 0)
    except Exception as error:
        print(f"[AVISO] No se pudieron cargar las fuentes: {error}")


def elegir_fuentes():
    """Llamar con la ventana ya creada. Devuelve {'texto': familia, 'titulo': familia|None}."""
    familias = set(tkfont.families())
    if "Montserrat" in familias:
        texto = "Montserrat"
    elif "Segoe UI" in familias:
        texto = "Segoe UI"
    else:
        texto = "Arial"
    titulo = "Montserrat ExtraBold" if "Montserrat ExtraBold" in familias else None
    return {"texto": texto, "titulo": titulo}


# ---------- Colores y degradados ----------
def hex_a_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def luminancia(color):
    r, g, b = (v / 255 for v in hex_a_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def mezclar(c1, c2, t):
    """Mezcla c1 con c2 (t de 0 a 1) y devuelve un color hexadecimal."""
    a, b = hex_a_rgb(c1), hex_a_rgb(c2)
    return "#%02X%02X%02X" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def hover_de(color):
    """Color un poco más claro u oscuro, para el efecto al pasar el mouse."""
    return mezclar(color, "#FFFFFF" if luminancia(color) < 0.45 else "#000000", 0.14)


def degradado(ancho, alto, color_a, color_b):
    """Imagen con degradado lineal a 45° (como pide el manual de marca)."""
    ancho, alto = max(2, int(ancho)), max(2, int(alto))
    base_w, base_h = 96, 36
    a, b = hex_a_rgb(color_a), hex_a_rgb(color_b)
    imagen = Image.new("RGB", (base_w, base_h))
    px = imagen.load()
    total = float(ancho + alto)
    for y in range(base_h):
        for x in range(base_w):
            t = (x / base_w * ancho + y / base_h * alto) / total
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
    return imagen.resize((ancho, alto), Image.BICUBIC)
