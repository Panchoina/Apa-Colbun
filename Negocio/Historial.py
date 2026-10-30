from datetime import datetime
from Negocio.Database import obtener_conexion
import os
import cv2

# Equivalencia entre las clases YOLO y PostgreSQL.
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
# Carpeta principal de capturas.
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

CARPETA_CAPTURAS = os.path.join(BASE_DIR, "Capturas")

# AQUI GUARDAMOS LA URL DE LA CAPTURA CUANDO SE AVISTA UN AVE
def guardar_captura(nombre_ave, frame):
    try:
        # Crear carpeta de la especie.
        carpeta_ave = os.path.join(CARPETA_CAPTURAS, nombre_ave)
        os.makedirs(carpeta_ave, exist_ok=True)
        # Generar nombre único para la fotografía.
        fecha = datetime.now()
        nombre_archivo = (f"{nombre_ave}_"f"{fecha.strftime('%Y%m%d_%H%M%S_%f')}.jpg")
        ruta_completa = os.path.join(carpeta_ave, nombre_archivo)
        # Guardar fotografía.
        resultado = cv2.imwrite(ruta_completa, frame)
        # Si es que no hay resultado
        if not resultado:
            print("[ERROR] No se pudo guardar la captura.")
            return None
        # Ruta relativa al proyecto.
        ruta_relativa = os.path.relpath(ruta_completa, BASE_DIR)
        print(f"[OK] Captura guardada: {ruta_relativa}")
        return ruta_relativa
    except Exception as error:
        print(f"[ERROR] Al guardar captura: {error}")
        return None
# REGISTRAR AVISTAMIENTO EN LA DB
def registrar_avistamiento(nombre_ave, confianza, urlimagen=None):
    try:
        # Obtener el ID correspondiente a la clase YOLO.
        id_ave = CLASES_AVE.get(nombre_ave)
        # Si la variable id_ave no hay nada
        if id_ave is None:
            print(f"[AVISO] Clase no registrada: {nombre_ave}")
            return None
        # Convertimos la confianza en un porcentaje
        confianza = float(confianza) * 100
    
        if not 0 <= confianza <= 100:
            raise ValueError("Confianza fuera de rango.")
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                fecha = datetime.now()
                # Registrar fecha y hora.
                cursor.execute("""
                    INSERT INTO tiempo
                        (anio, mes, dia, hora, minuto, segundo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id_tiempo
                """, (
                    fecha.year,
                    fecha.month,
                    fecha.day,
                    fecha.hour,
                    fecha.minute,
                    fecha.second
                ))
                id_fecha = cursor.fetchone()[0]
                # Registrar avistamiento.
                cursor.execute("""
                    INSERT INTO historial
                        (id_ave, id_fecha, confianza, urlimagen)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id_historial
                """, (
                    id_ave,
                    id_fecha,
                    round(confianza, 2),
                    urlimagen
                ))
                id_historial = cursor.fetchone()[0]

        print(
            f"[OK] Avistamiento guardado: "
            f"{nombre_ave} | {confianza:.2f}%"
        )

        return id_historial

    except Exception as error:
        print(f"[ERROR] No se pudo guardar el avistamiento: {error}")
        return None
# PARA EL HISTORIAL EN EL MODULO DE LA CÁMARA, MOSTRAR EL ULTIMO AVISTAMIENTO
def obtener_ultimo_avistamiento():
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        a.nombre,
                        a.nombrecientifico,
                        a.descripcion,
                        a.estadoconservacion,
                        h.confianza,
                        h.urlimagen,
                        t.anio,
                        t.mes,
                        t.dia,
                        t.hora,
                        t.minuto,
                        t.segundo
                    FROM historial h
                    INNER JOIN ave a ON a.id_ave = h.id_ave
                    INNER JOIN tiempo t ON t.id_tiempo = h.id_fecha
                    ORDER BY h.id_historial DESC
                    LIMIT 1
                """)
                return cursor.fetchone()
    except Exception as error:
        print(f"[ERROR] No se pudo obtener el último avistamiento: {error}")
        return None
# OBTENER EL HISTORIAL COMPLETO
def obtener_historial():
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        a.nombre,
                        a.nombrecientifico,
                        h.confianza,
                        h.urlimagen,
                        t.anio,
                        t.mes,
                        t.dia,
                        t.hora,
                        t.minuto,
                        t.segundo
                    FROM historial h
                    INNER JOIN ave a ON a.id_ave = h.id_ave
                    INNER JOIN tiempo t ON t.id_tiempo = h.id_fecha
                    ORDER BY h.id_historial DESC
                """)
                return cursor.fetchall()
    except Exception as error:
        print(f"[ERROR] No se pudo consultar el historial: {error}")
        return []
