# =====================================================================
# Negocio/Aves.py — catálogo de aves que ve el visitante.
#
# Junta tres fuentes: la tabla `ave` de PostgreSQL, lo que editó el personal
# (tabla `ave_texto`, ver Negocio/Textos.py) y el contenido de Negocio/Catalogo.py.
# AVES es la lista que usa toda la interfaz; se modifica siempre "en el lugar" para
# que las pantallas que tienen un ave abierta sigan apuntando al mismo objeto.
# =====================================================================
from Negocio import Catalogo, Conservacion, Textos
from Negocio.Database import obtener_conexion

# Estado de un ave visible para el visitante (la otra opción es "inactiva")
ESTADO_ACTIVA = "activa"


# ---------- Lectura de la base de datos ----------
def obtener_aves():
    """Filas de la tabla `ave` (con su familia) como diccionarios. [] si la base no responde."""
    consulta = """
        SELECT
            a.id_ave,
            a.nombrecientifico,
            a.estadoconservacion,
            a.urlimagen,
            a.urlsonido,
            a.activa,
            f.nombrefamilia
        FROM ave AS a
        LEFT JOIN familia AS f
            ON a.id_familia = f.id_familia
        ORDER BY a.id_ave;
    """
    try:
        Textos.asegurar_esquema()       # crea ave_texto / ave.activa si la base es nueva
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(consulta)
                columnas = [columna.name for columna in cursor.description]
                return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
    except Exception as error:
        # Sin base de datos la aplicación sigue funcionando con el catálogo incluido.
        print(f"[AVISO] No se pudo leer la base de datos ({error}). Se usa el catálogo local.")
        return []


# ---------- Armado del catálogo ----------
def _textos_ave(id_ave, fila, editados):
    """Textos del ave en los dos idiomas: {"es": {...}, "en": {...}}.

    Para cada campo gana el primero que exista:
      1) la tabla ave_texto (textos del ave, editables por el personal)  2) Catalogo.py.
    Si un idioma no tiene un campo, se usa el del otro idioma (nunca queda en blanco).
    "editado" indica si algo difiere de los textos originales (Catalogo.py).
    """
    textos = {}
    for lang in Textos.IDIOMAS:
        info = Catalogo.info(id_ave, lang) or {}
        base = {"nombre": info.get("name"), "descripcion": info.get("description"),
                "dato": info.get("fun_fact"), "habitat": info.get("habitat"), "dieta": info.get("diet")}
        propio = editados.get(lang, {})
        textos[lang] = {c: propio.get(c) or base.get(c) or "" for c in Textos.CAMPOS}
        textos[lang]["traducido"] = propio.get("traducido", False)
        # Todas las aves tienen filas en ave_texto: "editado" es que el personal cambió algo
        textos[lang]["editado"] = any(
            (propio.get(c) or "") != (base.get(c) or "") for c in Textos.CAMPOS if propio.get(c))
    # Campos vacíos en un idioma: se completan con el otro
    for lang, otro in (("es", "en"), ("en", "es")):
        for c in Textos.CAMPOS:
            textos[lang][c] = textos[lang][c] or textos[otro][c]
    return textos


def aplicar_textos(ave, lang):
    """Copia a los campos que muestra la interfaz los textos del idioma pedido."""
    t = ave["textos"].get(lang) or ave["textos"]["es"]
    ave["nombre"] = t["nombre"] or f"Bird {ave['id']}"
    ave["nombre_local"] = ave["textos"]["es"]["nombre"]
    ave["descripcion"], ave["dato"] = t["descripcion"], t["dato"]
    ave["habitat"], ave["dieta"] = t["habitat"], t["dieta"]
    ave["trivia"] = (Catalogo.info(ave["id"], lang) or {}).get("trivia") or []


def cargar_catalogo(lang="es"):
    """Arma el catálogo (base de datos + ediciones del personal + Catalogo.py).
    Hace consultas a PostgreSQL: llamar al iniciar o desde un hilo aparte."""
    por_id = {fila["id_ave"]: fila for fila in obtener_aves()}
    try:
        editados = Textos.cargar() if por_id else {}
    except Exception as error:
        print(f"[AVISO] No se pudieron leer los textos editados: {error}")
        editados = {}
    ids = sorted(set(por_id) | set(Catalogo.AVES_INFO))
    catalogo = []
    for id_ave in ids:
        fila = por_id.get(id_ave, {})
        info = Catalogo.info(id_ave, "es") or {}
        ave = {
            "id": id_ave,
            "textos": _textos_ave(id_ave, fila, editados.get(id_ave, {})),
            "cientifico": fila.get("nombrecientifico") or info.get("scientific") or "",
            "estado": ESTADO_ACTIVA if fila.get("activa", True) else "inactiva",
            "conservacion": Conservacion.normalizar(fila.get("estadoconservacion")),   # 'LC', 'VU'…
            "imagen": fila.get("urlimagen") or info.get("image") or "",
            "audio": fila.get("urlsonido") or info.get("sound") or "",
        }
        aplicar_textos(ave, lang)
        catalogo.append(ave)
    catalogo.sort(key=lambda a: a["nombre"])
    return catalogo


# ---------- Catálogo en uso ----------
# Se carga una vez al importar este módulo (al abrir la aplicación), en español.
AVES = cargar_catalogo("es")


def aplicar_idioma_catalogo(lang):
    """Cambia los textos de las aves al idioma elegido. Cada idioma tiene sus propios
    textos guardados, así que cambiar EN/ES nunca pisa lo que editó el personal."""
    for ave in AVES:
        aplicar_textos(ave, lang)
    AVES.sort(key=lambda a: a["nombre"])


def reemplazar_catalogo(nuevo):
    """Pone el catálogo recién leído en AVES sin cambiar los objetos: así las vistas que
    tienen un ave abierta siguen apuntando a la misma (ya actualizada)."""
    por_id = {a["id"]: a for a in AVES}
    resultado = []
    for ave in nuevo:
        actual = por_id.get(ave["id"])
        if actual is not None:
            actual.clear()
            actual.update(ave)
            ave = actual
        resultado.append(ave)
    AVES[:] = resultado
