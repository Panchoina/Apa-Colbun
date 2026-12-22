# =====================================================================
# Negocio/Database.py — conexión con PostgreSQL.
#
# Los datos de acceso se leen de variables de entorno (nunca se escriben en el código):
#   DB_PASSWORD   obligatoria
#   La IP del servidor se toma de Negocio/Ajustes.py (se cambia desde el panel del
#   personal; si no se ha guardado, de la variable DB_HOST)
#   DB_PORT       opcional (por defecto 5432)
#   DB_NAME       opcional (por defecto Apa)
#   DB_USER       opcional (por defecto postgres)
#
# En Windows se guardan una vez con:   setx DB_PASSWORD "la_contraseña"
# =====================================================================
import os

import psycopg

from Negocio import Ajustes


def obtener_conexion(host=None):
    """Abre una conexión nueva. Usar con `with` para que se cierre sola:

        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute(...)

    Al salir del `with` sin errores se confirman los cambios (commit); si hubo un
    error se deshacen (rollback). Lanza KeyError si falta DB_PASSWORD.
    """
    return psycopg.connect(
        host=host or Ajustes.ip_servidor(),        # se lee cada vez: un cambio rige al tiro
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "Apa"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5                           # segundos antes de rendirse si no responde
    )


def probar_conexion(host=None):
    """Devuelve (nombre de la base, versión de PostgreSQL). Sirve para comprobar la conexión."""
    with obtener_conexion(host) as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT current_database(), version()")
            return cursor.fetchone()
