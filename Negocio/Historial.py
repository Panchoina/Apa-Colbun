# =====================================================================
# Negocio/Historial.py — avistamientos: guardar y consultar.
#
# Contiene, por secciones:
#   Guardar         foto en Capturas/<especie>/ y registro en PostgreSQL (tablas tiempo + historial)
#   Consultas       último avistamiento e historial completo
#   Aves de hoy     avistamientos del día (base de datos en un hilo + fotos de la carpeta)
#   Resúmenes       una foto por intervalo, conteo por especie y hora con más actividad
#   Modo separado   avistamientos nuevos para un kiosco que NO detecta (ver Detector.py)
#
# La foto de cada avistamiento se guarda también DENTRO de la base (columna
# historial.foto). Así, si la detección corre en otro PC, el kiosco recibe la foto
# junto con el registro y no hace falta compartir carpetas entre los equipos.
# =====================================================================
import os
import re
import threading
import time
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
# Carpeta principal de capturas.
BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

CARPETA_CAPTURAS = os.path.join(BASE_DIR, "Capturas")

# Avistamientos que no se pudieron guardar en PostgreSQL (por ejemplo, si la base
# de datos está caída). Así el visitante igual los ve en "Aves de hoy".
_RESPALDO = []
# Cache de la consulta del día, para no golpear la base en cada pantalla.
_CACHE_SEGUNDOS = 10

# Capturas mal clasificadas por el modelo: no se muestran al visitante.
# Se escribe el nombre del archivo (o parte de él), por ejemplo:
#   "Cisne de cuello negro_20261105_221344_020012.jpg"
DESCARTADAS = {
    "Cisne de cuello negro_20261105_221344_020012.jpg",
}


def _descartada(url):
    return bool(url) and any(d in str(url) for d in DESCARTADAS)


def _invalidar_cache():
    _ESTADO["t"] = 0.0


# ---------------------------------------------------------------------------
# Foto dentro de la base de datos
# ---------------------------------------------------------------------------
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


def _ruta_local(urlimagen):
    """Ruta absoluta en ESTE PC para una ruta relativa guardada por cualquier PC."""
    relativa = str(urlimagen).replace("\\", os.sep).replace("/", os.sep)
    return os.path.join(BASE_DIR, relativa)


def _guardar_copia_local(urlimagen, foto):
    """Escribe en Capturas/ la foto recibida desde la base (si aún no está en este PC).
    Así el resto de la app la encuentra en la misma ruta que en el PC que la tomó."""
    if not urlimagen or not foto:
        return
    ruta = _ruta_local(urlimagen)
    if os.path.isfile(ruta):
        return
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "wb") as archivo:
            archivo.write(bytes(foto))
    except OSError as error:
        print(f"[AVISO] No se pudo guardar la copia local de la foto: {error}")


# ---------------------------------------------------------------------------
# Guardar un avistamiento
# ---------------------------------------------------------------------------
# Guarda la foto de la captura cuando se confirma un ave y devuelve su ruta relativa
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


# Registra el avistamiento en la base de datos (tablas tiempo + historial)
def registrar_avistamiento(nombre_ave, confianza, urlimagen=None, foto=None):
    """`foto`: bytes JPEG del recorte del ave (opcional); se guarda en historial.foto."""
    # Obtener el ID correspondiente a la clase YOLO.
    id_ave = CLASES_AVE.get(nombre_ave)
    # Si la variable id_ave no hay nada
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
                        (id_ave, id_fecha, confianza, urlimagen, foto)
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id_historial
                """, (
                    id_ave,
                    id_fecha,
                    round(confianza, 2),
                    urlimagen,
                    foto
                ))
                id_historial = cursor.fetchone()[0]

        print(
            f"[OK] Avistamiento guardado: "
            f"{nombre_ave} | {confianza:.2f}%"
        )
        _invalidar_cache()
        return id_historial

    except Exception as error:
        print(f"[ERROR] No se pudo guardar el avistamiento: {error}")
        # Lo dejamos en memoria para que igual aparezca en el historial del día.
        _RESPALDO.append({
            "id_ave": id_ave,
            "cientifico": None,
            "urlimagen": urlimagen,
            "momento": datetime.now(),
        })
        _invalidar_cache()
        return None


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
# Último avistamiento registrado (con los datos del ave)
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


# Historial completo, del más reciente al más antiguo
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


# ---------------------------------------------------------------------------
# Aves de hoy (vista del visitante: sin confianza ni datos técnicos)
# ---------------------------------------------------------------------------
# La consulta a PostgreSQL se hace en un hilo aparte: la interfaz nunca espera a la
# base de datos. Además se leen las fotos de la carpeta Capturas, así el carrusel
# muestra las capturas del día aunque la base de datos no responda.
_ESTADO = {"db": [], "t": 0.0, "hilo": None, "listo": False}
_PATRON_ARCHIVO = re.compile(r"_(\d{8})_(\d{6})_\d+\.\w+$")
_ID_POR_CARPETA = {k.lower(): v for k, v in CLASES_AVE.items()}


def _consultar_db(hoy):
    filas, faltan = [], []
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            asegurar_columna_foto(cursor)
            cursor.execute("""
                SELECT h.id_historial, h.id_ave, a.nombrecientifico, h.urlimagen, h.foto IS NOT NULL,
                       t.anio, t.mes, t.dia, t.hora, t.minuto, t.segundo
                FROM historial h
                INNER JOIN ave a ON a.id_ave = h.id_ave
                INNER JOIN tiempo t ON t.id_tiempo = h.id_fecha
                WHERE t.anio = %s AND t.mes = %s AND t.dia = %s
            """, (hoy.year, hoy.month, hoy.day))
            for (id_hist, id_ave, cientifico, url, tiene_foto, anio, mes, dia,
                 hora, minuto, segundo) in cursor.fetchall():
                filas.append({
                    "id_ave": id_ave, "cientifico": cientifico, "urlimagen": url,
                    "momento": datetime(anio, mes, dia, hora, minuto, segundo),
                })
                # Foto tomada en otro PC que todavía no está en este: se descarga abajo
                if url and tiene_foto and not os.path.isfile(_ruta_local(url)):
                    faltan.append(id_hist)
            if faltan:
                cursor.execute("SELECT urlimagen, foto FROM historial WHERE id_historial = ANY(%s)", (faltan,))
                for url, foto in cursor.fetchall():
                    _guardar_copia_local(url, foto)
    return filas


def _refrescar():
    try:
        _ESTADO["db"] = _consultar_db(datetime.now())
    except Exception as error:
        print(f"[AVISO] Sin conexión a la base de datos para el historial del día: {error}")
    finally:
        _ESTADO["t"] = time.monotonic()
        _ESTADO["listo"] = True
        _ESTADO["hilo"] = None


def precargar():
    """Inicia (si hace falta) la lectura de la base de datos en segundo plano."""
    hilo = _ESTADO["hilo"]
    if hilo is not None and hilo.is_alive():
        return
    _ESTADO["hilo"] = threading.Thread(target=_refrescar, daemon=True)
    _ESTADO["hilo"].start()


def _fotos_en_carpeta(hoy):
    """Capturas de hoy guardadas en disco: Capturas/<clase>/<clase>_AAAAMMDD_HHMMSS_x.jpg"""
    filas = []
    if not os.path.isdir(CARPETA_CAPTURAS):
        return filas
    dia = hoy.strftime("%Y%m%d")
    for clase in os.listdir(CARPETA_CAPTURAS):
        id_ave = _ID_POR_CARPETA.get(clase.lower())
        carpeta = os.path.join(CARPETA_CAPTURAS, clase)
        if id_ave is None or not os.path.isdir(carpeta):
            continue
        for nombre in os.listdir(carpeta):
            m = _PATRON_ARCHIVO.search(nombre)
            if not m or m.group(1) != dia:
                continue
            try:
                momento = datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
            except ValueError:
                continue
            filas.append({
                "id_ave": id_ave, "cientifico": None, "momento": momento,
                "urlimagen": os.path.relpath(os.path.join(carpeta, nombre), BASE_DIR),
            })
    return filas


def obtener_avistamientos_hoy(forzar=False):
    """Avistamientos de hoy, del más reciente al más antiguo (no bloquea).

    Cada elemento: {id_ave, cientifico, urlimagen, momento (datetime)}.
    """
    ahora = time.monotonic()
    if forzar or not _ESTADO["listo"] or ahora - _ESTADO["t"] > _CACHE_SEGUNDOS:
        precargar()
    hoy = datetime.now()
    filas = list(_ESTADO["db"])
    conocidas = {os.path.normpath(f["urlimagen"]) for f in filas if f.get("urlimagen")}
    extras = [f for f in _RESPALDO if f["momento"].date() == hoy.date()]
    extras += _fotos_en_carpeta(hoy)
    for f in extras:
        url = os.path.normpath(f["urlimagen"]) if f.get("urlimagen") else None
        if url and url in conocidas:
            continue
        if url:
            conocidas.add(url)
        filas.append(f)
    filas = [f for f in filas if not _descartada(f.get("urlimagen"))]
    filas.sort(key=lambda f: f["momento"], reverse=True)
    return filas


# ---------------------------------------------------------------------------
# Resúmenes
# ---------------------------------------------------------------------------
def filtrar_por_intervalo(filas, minutos=60):
    """Deja como máximo una foto cada `minutos` minutos (de la más antigua a la más nueva)."""
    elegidas, ultimo = [], None
    for fila in sorted(filas, key=lambda f: f["momento"]):
        if not fila.get("urlimagen"):
            continue
        if ultimo is None or (fila["momento"] - ultimo).total_seconds() >= minutos * 60:
            elegidas.append(fila)
            ultimo = fila["momento"]
    return elegidas


def fotos_del_dia(id_ave, minutos=60):
    """Fotos de una especie tomadas hoy, una por hora como máximo (para el carrusel)."""
    filas = [f for f in obtener_avistamientos_hoy() if f["id_ave"] == id_ave]
    return filtrar_por_intervalo(filas, minutos)


def resumir_por_ave(filas):
    """Agrupa los avistamientos por especie: veces vistas, última vez y última foto."""
    por_ave = {}
    for fila in sorted(filas, key=lambda f: f["momento"]):
        r = por_ave.setdefault(fila["id_ave"], {
            "id_ave": fila["id_ave"],
            "cientifico": fila.get("cientifico"),
            "veces": 0,
            "ultima": None,
            "foto": None,
        })
        r["veces"] += 1
        r["ultima"] = fila["momento"]
        if fila.get("urlimagen"):
            r["foto"] = fila["urlimagen"]
    return sorted(por_ave.values(), key=lambda r: r["ultima"], reverse=True)


def hora_pico(filas):
    """Hora del día (0-23) con más avistamientos; None si no hay datos."""
    if not filas:
        return None
    conteo = {}
    for fila in filas:
        conteo[fila["momento"].hour] = conteo.get(fila["momento"].hour, 0) + 1
    return max(conteo, key=lambda h: (conteo[h], h))


# ---------------------------------------------------------------------------
# Modo separado: el kiosco no detecta, solo se entera de lo que detectó otro PC
# ---------------------------------------------------------------------------
_CLASE_POR_ID = {v: k for k, v in CLASES_AVE.items()}


def ultimo_id_historial():
    """Id del avistamiento más reciente (0 si no hay ninguno)."""
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            cursor.execute("SELECT coalesce(max(id_historial), 0) FROM historial")
            return cursor.fetchone()[0]


def avistamientos_nuevos(desde_id):
    """Avistamientos con id mayor a `desde_id`, del más antiguo al más nuevo.
    Cada uno: {id, id_ave, clase, urlimagen, foto (bytes o None), momento}.
    De paso deja una copia de cada foto en Capturas/ de este PC."""
    nuevos = []
    with obtener_conexion() as conexion:
        with conexion.cursor() as cursor:
            asegurar_columna_foto(cursor)
            cursor.execute("""
                SELECT h.id_historial, h.id_ave, h.urlimagen, h.foto,
                       t.anio, t.mes, t.dia, t.hora, t.minuto, t.segundo
                FROM historial h
                INNER JOIN tiempo t ON t.id_tiempo = h.id_fecha
                WHERE h.id_historial > %s
                ORDER BY h.id_historial
                LIMIT 20
            """, (desde_id,))
            for (id_hist, id_ave, url, foto, anio, mes, dia, hora, minuto, segundo) in cursor.fetchall():
                _guardar_copia_local(url, foto)
                nuevos.append({
                    "id": id_hist, "id_ave": id_ave, "clase": _CLASE_POR_ID.get(id_ave, str(id_ave)),
                    "urlimagen": url, "foto": bytes(foto) if foto else None,
                    "momento": datetime(anio, mes, dia, hora, minuto, segundo),
                })
    if nuevos:
        _invalidar_cache()                          # "Aves de hoy" se actualiza sola
    return nuevos
