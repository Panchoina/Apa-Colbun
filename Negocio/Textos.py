"""
Textos.py — textos de las aves editados por el personal (en PostgreSQL).

Tabla `ave_texto`: los textos de cada ave, una fila por ave y por idioma ('es', 'en').
La tabla `ave` ya no guarda nombre ni descripción: solo lo que no depende del idioma.
Los textos originales vienen de Negocio/Catalogo.py (Insercion_de_aves.sql los carga) y
el personal los edita desde el panel. Un campo vacío se completa con Catalogo.py.
La columna `ave.activa` indica si el ave se muestra al visitante.

Todas las funciones abren su propia conexión y están pensadas para llamarse desde un
hilo aparte (la interfaz nunca espera a la base de datos).
"""
from Negocio import Catalogo
from Negocio.Database import obtener_conexion

IDIOMAS = ("es", "en")
CAMPOS = ("nombre", "descripcion", "dato", "habitat", "dieta")

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS ave_texto (
    id_ave       INTEGER     NOT NULL REFERENCES ave(id_ave) ON DELETE CASCADE,
    id_idioma    VARCHAR(5)  NOT NULL,
    nombre       VARCHAR(120),
    descripcion  TEXT,
    dato         TEXT,
    habitat      TEXT,
    dieta        TEXT,
    traducido    BOOLEAN     NOT NULL DEFAULT false,
    actualizado  TIMESTAMP   NOT NULL DEFAULT now(),
    PRIMARY KEY (id_ave, id_idioma)
);
ALTER TABLE ave ADD COLUMN IF NOT EXISTS activa BOOLEAN NOT NULL DEFAULT true;
"""
_esquema_listo = False


def asegurar_esquema():
    """Crea la tabla y la columna si todavía no existen (por ejemplo, en una base nueva).
    Solo agrega cosas: nunca borra ni modifica datos."""
    global _esquema_listo
    if _esquema_listo:
        return
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(_ESQUEMA)
    _esquema_listo = True


def cargar():
    """{id_ave: {idioma: {campo: texto, "traducido": bool}}} con lo editado por el personal."""
    asegurar_esquema()
    textos = {}
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute(f"SELECT id_ave, id_idioma, {', '.join(CAMPOS)}, traducido FROM ave_texto")
            for fila in cursor.fetchall():
                id_ave, idioma, *valores, traducido = fila
                datos = {c: v for c, v in zip(CAMPOS, valores) if v}
                datos["traducido"] = bool(traducido)
                textos.setdefault(id_ave, {})[idioma] = datos
    return textos


def guardar_ave(id_ave, textos, urlimagen, urlsonido, activa, conservacion=None):
    """Guarda todo en una sola transacción (si algo falla no queda nada a medias).

    textos: {idioma: {campo: texto, "traducido": bool}}.
    conservacion: código UICN ('LC', 'VU'…); None = no se cambia. Lanza una excepción si falla.
    """
    asegurar_esquema()
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            for idioma, datos in textos.items():
                if idioma not in IDIOMAS:
                    continue
                valores = [(datos.get(c) or "").strip() or None for c in CAMPOS]
                cursor.execute(f"""
                    INSERT INTO ave_texto (id_ave, id_idioma, {', '.join(CAMPOS)}, traducido, actualizado)
                    VALUES (%s, %s, {', '.join(['%s'] * len(CAMPOS))}, %s, now())
                    ON CONFLICT (id_ave, id_idioma) DO UPDATE SET
                        {', '.join(f'{c} = EXCLUDED.{c}' for c in CAMPOS)},
                        traducido = EXCLUDED.traducido, actualizado = now()
                """, (id_ave, idioma, *valores, bool(datos.get("traducido"))))
            cursor.execute(
                "UPDATE ave SET urlimagen = %s, urlsonido = %s, activa = %s,"
                " estadoconservacion = coalesce(%s, estadoconservacion) WHERE id_ave = %s",
                (urlimagen or None, urlsonido or None, bool(activa), conservacion, id_ave))
            if cursor.rowcount == 0:
                raise ValueError(f"El ave {id_ave} no existe en la tabla ave")


def textos_originales(id_ave):
    """Textos originales del ave (Catalogo.py): {idioma: {campo: texto}}."""
    originales = {}
    for idioma in IDIOMAS:
        info = Catalogo.info(id_ave, idioma)
        if info:
            originales[idioma] = {"nombre": info.get("name"), "descripcion": info.get("description"),
                                  "dato": info.get("fun_fact"), "habitat": info.get("habitat"),
                                  "dieta": info.get("diet")}
    return originales


def restablecer_ave(id_ave, urlimagen, urlsonido):
    """Vuelve el ave a lo predeterminado: escribe de nuevo sus textos originales (en los
    dos idiomas), deja la imagen y el sonido originales y la marca como activa.
    No borra las filas de ave_texto: así el ave nunca se queda sin nombre en la base.
    Todo en una sola transacción. Lanza una excepción si falla."""
    asegurar_esquema()
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            for idioma, datos in textos_originales(id_ave).items():
                cursor.execute(f"""
                    INSERT INTO ave_texto (id_ave, id_idioma, {', '.join(CAMPOS)}, traducido, actualizado)
                    VALUES (%s, %s, {', '.join(['%s'] * len(CAMPOS))}, false, now())
                    ON CONFLICT (id_ave, id_idioma) DO UPDATE SET
                        {', '.join(f'{c} = EXCLUDED.{c}' for c in CAMPOS)},
                        traducido = false, actualizado = now()
                """, (id_ave, idioma, *[datos.get(c) for c in CAMPOS]))
            cursor.execute(
                "UPDATE ave SET urlimagen = %s, urlsonido = %s, activa = true WHERE id_ave = %s",
                (urlimagen or None, urlsonido or None, id_ave))
            if cursor.rowcount == 0:
                raise ValueError(f"El ave {id_ave} no existe en la tabla ave")


def firma():
    """Valor que cambia cada vez que alguien edita un ave (desde cualquier PC).
    Es una consulta muy liviana: sirve para saber si hay que recargar el catálogo."""
    asegurar_esquema()
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("""
                SELECT (SELECT max(actualizado) FROM ave_texto)::text,
                       (SELECT string_agg(id_ave || ':' || activa || ':' || coalesce(urlimagen, '')
                                          || ':' || coalesce(urlsonido, '')
                                          || ':' || coalesce(estadoconservacion, ''), ',' ORDER BY id_ave)
                        FROM ave)
            """)
            return cursor.fetchone()
