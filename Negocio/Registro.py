# =====================================================================
# Negocio/Registro.py — SERVIDOR: guarda cada avistamiento confirmado.
#
# Es la parte de "guardar" que antes estaba en Historial.py (el resto de Historial,
# las consultas para las pantallas, quedó en cliente/Negocio/Historial.py).
#
#   1. La foto del ave se guarda en Capturas/<especie>/ de este PC.
#   2. El avistamiento se registra en PostgreSQL (tablas tiempo + historial), con la
#      foto también DENTRO de la base (historial.foto): así el PC cliente la recibe
#      junto con el registro, sin compartir carpetas.
#
# OJO: CLASES_AVE también está en cliente/Negocio/Historial.py. Si se agrega una
# especie al modelo, hay que agregarla en los dos.
# =====================================================================
import os
from datetime import datetime

import cv2

from Negocio.Database import obtener_conexion

# Equivalencia entre las clases del modelo YOLO (best.pt) y el id_ave de PostgreSQL.
# Los nombres deben ser idénticos a los del modelo (incluidas mayúsculas y faltas).
CLASES_AVE = {
    "Tagua comun": 1,
    "Cisne de cuello negro": 2,
    "Gaviota de Frankling": 3,
    "Huala": 4,
    "Pato Cuchara": 5,
    "Pato Jergon": 6,
    "pato rana pico delgado": 7,
    "Yeco": 8
}

# Carpeta raíz del servidor y carpeta de capturas
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_CAPTURAS = os.path.join(BASE_DIR, "Capturas")

_COLUMNA_FOTO = {"lista": False}


def asegurar_columna_foto(cursor):
    """Agrega la columna historial.foto si todavía no existe (solo agrega, no borra nada).
    Para deshacerlo:  ALTER TABLE historial DROP COLUMN foto;"""
    if not _COLUMNA_FOTO["lista"]:
        cursor.execute("ALTER TABLE historial ADD COLUMN IF NOT EXISTS foto BYTEA")
        _COLUMNA_FOTO["lista"] = True


def foto_a_bytes(frame, calidad=88):
    """Imagen de OpenCV -> bytes JPEG (para guardarla en la base)."""
    if frame is None:
        return None
    ok, datos = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, calidad])
    return datos.tobytes() if ok else None


# Guarda la foto de la captura cuando se confirma un ave y devuelve el NOMBRE del archivo
def guardar_captura(nombre_ave, frame):
    """La foto queda en Capturas/<especie>/<archivo>. En la base se guarda solo <archivo>
    (igual que ave.urlimagen): la carpeta se deduce del ave, así la ruta no depende de
    si este PC usa Windows (\\) o Linux (/)."""
    try:
        # Crear carpeta de la especie.
        carpeta_ave = os.path.join(CARPETA_CAPTURAS, nombre_ave)
        os.makedirs(carpeta_ave, exist_ok=True)
        # Generar nombre único para la fotografía.
        fecha = datetime.now()
        nombre_archivo = f"{nombre_ave}_{fecha.strftime('%Y%m%d_%H%M%S_%f')}.jpg"
        ruta_completa = os.path.join(carpeta_ave, nombre_archivo)
        # Guardar fotografía.
        if not cv2.imwrite(ruta_completa, frame):
            print("[ERROR] No se pudo guardar la captura.")
            return None
        print(f"[OK] Captura guardada: {os.path.relpath(ruta_completa, BASE_DIR)}")
        return nombre_archivo
    except Exception as error:
        print(f"[ERROR] Al guardar captura: {error}")
        return None


# Registra el avistamiento en la base de datos (tablas tiempo + historial)
def registrar_avistamiento(nombre_ave, confianza, urlimagen=None, foto=None):
    """`foto`: bytes JPEG del recorte del ave (opcional); se guarda en historial.foto."""
    id_ave = CLASES_AVE.get(nombre_ave)
    if id_ave is None:
        print(f"[AVISO] Clase no registrada: {nombre_ave}")
        return None
    try:
        # Convertimos la confianza en un porcentaje
        confianza = float(confianza) * 100
        if not 0 <= confianza <= 100:
            raise ValueError("Confianza fuera de rango.")
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                asegurar_columna_foto(cursor)
                fecha = datetime.now()
                # Registrar fecha y hora.
                cursor.execute("""
                    INSERT INTO tiempo
                        (anio, mes, dia, hora, minuto, segundo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id_tiempo
                """, (fecha.year, fecha.month, fecha.day, fecha.hour, fecha.minute, fecha.second))
                id_fecha = cursor.fetchone()[0]
                # Registrar avistamiento.
                cursor.execute("""
                    INSERT INTO historial
                        (id_ave, id_fecha, confianza, urlimagen, foto)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id_historial
                """, (id_ave, id_fecha, round(confianza, 2), urlimagen, foto))
                id_historial = cursor.fetchone()[0]
        print(f"[OK] Avistamiento guardado: {nombre_ave} | {confianza:.2f}%")
        return id_historial
    except Exception as error:
        # La foto igual quedó en Capturas/ de este PC; solo falta el registro en la base.
        print(f"[ERROR] No se pudo guardar el avistamiento: {error}")
        return None
