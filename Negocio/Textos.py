"""
Textos.py — textos de las aves editados por el personal (en PostgreSQL).

Tabla `ave_texto`: una fila por ave y por idioma ('es', 'en'). Solo existen filas para
las aves que el personal editó; para el resto la aplicación usa Negocio/Catalogo.py.
La columna `ave.activa` indica si el ave se muestra al visitante.

Todas las funciones abren su propia conexión y están pensadas para llamarse desde un
hilo aparte (la interfaz nunca espera a la base de datos).
"""
from Negocio.Database import obtener_conexion

IDIOMAS = ("es", "en")
CAMPOS = ("nombre", "descripcion", "dato", "habitat", "dieta")

_ESQUEMA = """
CREATE TABLE IF NOT EXISTS ave_texto (
    id_ave       INTEGER     NOT NULL REFERENCES ave(id_ave) ON DELETE CASCADE,
    idioma       VARCHAR(5)  NOT NULL,
    nombre       VARCHAR(120),
    descripcion  TEXT,
    dato         TEXT,
    habitat      TEXT,
    dieta        TEXT,
    traducido    BOOLEAN     NOT NULL DEFAULT false,
    actualizado  TIMESTAMP   NOT NULL DEFAULT now(),
    PRIMARY KEY (id_ave, idioma)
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
            cursor.execute(f"SELECT id_ave, idioma, {', '.join(CAMPOS)}, traducido FROM ave_texto")
            for fila in cursor.fetchall():
                id_ave, idioma, *valores, traducido = fila
                datos = {c: v for c, v in zip(CAMPOS, valores) if v}
                datos["traducido"] = bool(traducido)
                textos.setdefault(id_ave, {})[idioma] = datos
    return textos


def guardar_ave(id_ave, textos, urlimagen, urlsonido, activa):
    """Guarda todo en una sola transacción (si algo falla no queda nada a medias).

    textos: {idioma: {campo: texto, "traducido": bool}}. Lanza una excepción si falla.
    """
    asegurar_esquema()
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            for idioma, datos in textos.items():
                if idioma not in IDIOMAS:
                    continue
                valores = [(datos.get(c) or "").strip() or None for c in CAMPOS]
                cursor.execute(f"""
                    INSERT INTO ave_texto (id_ave, idioma, {', '.join(CAMPOS)}, traducido, actualizado)
                    VALUES (%s, %s, {', '.join(['%s'] * len(CAMPOS))}, %s, now())
                    ON CONFLICT (id_ave, idioma) DO UPDATE SET
                        {', '.join(f'{c} = EXCLUDED.{c}' for c in CAMPOS)},
                        traducido = EXCLUDED.traducido, actualizado = now()
                """, (id_ave, idioma, *valores, bool(datos.get("traducido"))))
            cursor.execute(
                "UPDATE ave SET urlimagen = %s, urlsonido = %s, activa = %s WHERE id_ave = %s",
                (urlimagen or None, urlsonido or None, bool(activa), id_ave))
            if cursor.rowcount == 0:
                raise ValueError(f"El ave {id_ave} no existe en la tabla ave")


def restablecer_ave(id_ave, urlimagen, urlsonido):
    """Vuelve el ave a lo predeterminado: borra lo editado por el personal (en los dos
    idiomas), deja la imagen y el sonido originales y la marca como activa.
    Todo en una sola transacción. Lanza una excepción si falla."""
    asegurar_esquema()
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("DELETE FROM ave_texto WHERE id_ave = %s", (id_ave,))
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
                                          || ':' || coalesce(urlsonido, ''), ',' ORDER BY id_ave)
                        FROM ave)
            """)
            return cursor.fetchone()
