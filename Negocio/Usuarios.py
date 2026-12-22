# =====================================================================
# Negocio/Usuarios.py — usuarios del panel del personal (tabla `usuario`).
#
# En la base se guarda solo el hash bcrypt de la contraseña, nunca la contraseña.
# El visitante no tiene usuario: la app se usa sin iniciar sesión.
#
# Crear un usuario, o cambiar la contraseña de uno que ya existe (en la carpeta del Cliente):
#     python -m Negocio.Usuarios maria                  rol "guia"
#     python -m Negocio.Usuarios maria administrador
# La contraseña se pide dos veces y no se ve al escribirla.
#
# Los dos roles entran al mismo panel. Para quitarle el acceso a alguien, en pgAdmin:
#     UPDATE usuario SET activo = false WHERE nombreusuario = 'maria';
# =====================================================================
import re

import bcrypt
import psycopg

from Negocio.Database import obtener_conexion

ROLES = ("guia", "administrador")
LARGO_MIN = 8
BYTES_MAX = 72                      # bcrypt no admite contraseñas más largas
_PATRON_NOMBRE = re.compile(r"[a-z0-9._-]{3,50}")       # la misma regla que la tabla
# Se compara contra este hash cuando el usuario no existe: así la respuesta tarda lo mismo
# y no se puede adivinar qué nombres están registrados.
_HASH_FALSO = bcrypt.hashpw(b"-", bcrypt.gensalt())


class SinTabla(Exception):
    """La base responde, pero todavía no tiene la tabla usuario."""

    def __init__(self):
        super().__init__("Falta la tabla usuario: ejecuta el script de la base de datos")


def _normalizar(nombre):
    return str(nombre or "").strip().lower()


def verificar(nombre, clave):
    """{"id", "nombre", "rol"} si el usuario está activo y la contraseña es correcta; si no,
    None. Lanza SinTabla, o el error de conexión si la base no responde."""
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT id_usuario, nombreusuario, rol, clavehash
                    FROM usuario
                    WHERE nombreusuario = %s AND activo
                """, (_normalizar(nombre),))
                fila = cursor.fetchone()
    except psycopg.errors.UndefinedTable:
        raise SinTabla() from None
    datos = str(clave).encode("utf-8")
    valida = len(datos) <= BYTES_MAX and bcrypt.checkpw(datos, fila[3].encode() if fila else _HASH_FALSO)
    if not fila or not valida:
        return None
    return {"id": fila[0], "nombre": fila[1], "rol": fila[2]}


def guardar(nombre, clave, rol=None):
    """Crea el usuario o, si ya existe, le cambia la contraseña (y el rol, si se indica).
    Devuelve True si es nuevo. Lanza ValueError si los datos no sirven."""
    nombre = _normalizar(nombre)
    if not _PATRON_NOMBRE.fullmatch(nombre):
        raise ValueError("El usuario debe tener de 3 a 50 letras sin tilde, números, punto o guion, sin espacios")
    if rol is not None and rol not in ROLES:
        raise ValueError(f"El rol debe ser uno de estos: {', '.join(ROLES)}")
    datos = str(clave).encode("utf-8")
    if len(str(clave)) < LARGO_MIN:
        raise ValueError(f"La contraseña debe tener al menos {LARGO_MIN} caracteres")
    if len(datos) > BYTES_MAX:
        raise ValueError("La contraseña es demasiado larga")
    clave_hash = bcrypt.hashpw(datos, bcrypt.gensalt()).decode()
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    UPDATE usuario SET clavehash = %s, rol = coalesce(%s, rol)
                    WHERE nombreusuario = %s
                """, (clave_hash, rol, nombre))
                if cursor.rowcount:
                    return False
                cursor.execute("INSERT INTO usuario (nombreusuario, clavehash, rol) VALUES (%s, %s, %s)",
                               (nombre, clave_hash, rol or ROLES[0]))
                return True
    except psycopg.errors.UndefinedTable:
        raise SinTabla() from None


if __name__ == "__main__":
    import getpass
    import sys

    if len(sys.argv) not in (2, 3):
        print("Uso: python -m Negocio.Usuarios <usuario> [guia | administrador]")
        sys.exit(1)
    try:
        primera = getpass.getpass("Contraseña: ")
        if primera != getpass.getpass("Repite la contraseña: "):
            raise ValueError("Las contraseñas no coinciden")
        nuevo = guardar(sys.argv[1], primera, sys.argv[2] if len(sys.argv) == 3 else None)
        print("[OK] Usuario creado" if nuevo else "[OK] El usuario ya existía: se cambió su contraseña")
    except KeyError:
        print("[ERROR] Falta la variable DB_PASSWORD en este PC")
        sys.exit(1)
    except (ValueError, SinTabla, psycopg.Error) as error:
        print(f"[ERROR] {error}")
        sys.exit(1)
