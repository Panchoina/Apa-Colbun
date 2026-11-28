"""
ConfigRemota.py — SERVIDOR: configuración de la detección que se cambia desde el cliente.

El panel del personal (PC cliente) manda la IP de la cámara, el umbral y los votos
directo a este PC, por el mismo puerto del video (ver Componentes/Transmision.py):
    GET  http://<servidor>:8090/config   -> configuración vigente
    POST http://<servidor>:8090/config   -> cambiarla (se aplica al instante)

Para que nadie más en la red pueda cambiarla, cada envío va FIRMADO con la contraseña
de la base (variable DB_PASSWORD, la misma en los dos PC). La contraseña no viaja por
la red: solo una firma HMAC hecha con ella, que además vence en unos minutos.

Lo que se recibe queda guardado en config_deteccion.json (en esta carpeta), así se
mantiene aunque se reinicie Detector.py. Manda el último cambio: si después alguien
edita Config.py, al reiniciar se usan los valores de Config.py.
"""
import hashlib
import hmac
import json
import os
import threading
import time

from Config import BASE_DIR

ARCHIVO = os.path.join(BASE_DIR, "config_deteccion.json")                           # un .json donde guardamos las ips           
CLAVES = ("url_camara", "umbral", "votos")                                          # Claves que se usaran para las configuraciones base
UMBRAL_MIN, UMBRAL_MAX = 0.05, 0.99                                                 # Umbral maximo y minimo al escanear aves
VOTOS_MIN, VOTOS_MAX = 1, 100                                                       # Votos minimos y maximos al escanear aves
VIGENCIA_FIRMA_S = 300                                                              # tolera relojes algo desfasados entre los dos PC
#   Validaciones de las variablers entregadas
def validar(url_camara, umbral, votos):
    # Revisa y normaliza los valores. Lanza ValueError con un mensaje claro.
    url_camara = str(url_camara or "").strip()
    if not url_camara or any(c.isspace() for c in url_camara):
        raise ValueError("La dirección de la cámara no es válida")
    umbral = round(float(umbral), 2)
    if not UMBRAL_MIN <= umbral <= UMBRAL_MAX:
        raise ValueError(f"El umbral debe estar entre {UMBRAL_MIN} y {UMBRAL_MAX}")
    votos = int(votos)
    if not VOTOS_MIN <= votos <= VOTOS_MAX:
        raise ValueError(f"Los votos deben estar entre {VOTOS_MIN} y {VOTOS_MAX}")
    return {"url_camara": url_camara, "umbral": umbral, "votos": votos}
# Firma para comprobar que el cambio viene del panel del personal (y no de otro PC de la red)
def firmar(clave, tiempo, cuerpo):
    """Firma HMAC-SHA256 de (tiempo + cuerpo) con la contraseña compartida."""
    # Encodeamos la clave con encode("utf-8")
    # el tiempo lo convertimos en tiempo a texto para despues encodearlo
    # hashlib.sha256 es el algoritmo que se usa para calcularla
    # hexdigest() devuelve el resultado como una cadena de caracteres hexadecimales
    return hmac.new(clave.encode("utf-8"), str(tiempo).encode() + b"." + cuerpo, hashlib.sha256).hexdigest()
# Configuracion Remota del cliente al servidor
class ConfigRemota:
    def __init__(self, url_camara, umbral, votos):
        # Recibe los valores de Config.py y decide con cuáles arrancar.
        self.motor = None                                   # se asigna después de crear el motor
        self._lock = threading.Lock()
        self.base = validar(url_camara, umbral, votos)      # validamos los datos que le enviamos al server
        self.actual, self.origen = self._cargar()           
    # ---------- archivo ----------
    def _cargar(self):
        try:
            # Leemos el archivo de esta forma: abrimos el config_deteccion.json que esta guardado en la variable "ARCHIVO"
            # lo leemos con utf-8 para que capte las ñ y las tildes. Despues lo mandamos a otra variable llamada "archivo"
            with open(ARCHIVO, encoding="utf-8") as archivo:
                # cargamos el contenido de json en una variable llamada "datos"
                datos = json.load(archivo)
        except (OSError, ValueError):
            # Si es que no lo dejamos en none
            datos = None
        # Aca elegimos que configuracion usar y de donde sacamos
        if not isinstance(datos, dict):
            # Usamos la configuracion base 
            vigente = self.base
            # De donde se saco
            origen = "config_py"
        # Alguien editó Config.py después del último cambio del panel: manda Config.py
        elif datos.get("base") != self.base:
            # usamos la configuracion base
            vigente = self.base
            origen = "config_py_editado"   # alguien editó Config.py
        else:
            try:
                # recuperamos los datos de la variable claves (El * es como escribirlos 1 a uno, nos ahorramos la paja de escribirlos no ma xd )
                vigente = validar(*(datos.get(c) for c in CLAVES))
                origen =  "panel"
                # Si es que falla mandamos la configuracion base
            except (TypeError, ValueError):
                vigente = self.base
                origen = "config_py"
        self._guardar(vigente)
        return vigente, origen

    def _guardar(self, valores):
        try:
            with open(ARCHIVO, "w", encoding="utf-8") as archivo:
                json.dump({**valores, "base": self.base}, archivo, ensure_ascii=False, indent=2)
        except OSError as error:
            print(f"[AVISO] No se pudo guardar {ARCHIVO}: {error}")
    # ---------- lo que usa Transmision.py ----------
    def obtener(self):
        with self._lock:
            return dict(self.actual)

    def recibir(self, cuerpo, tiempo, firma, quien):
        """Procesa un POST /config. Devuelve (código HTTP, respuesta)."""
        clave = os.environ.get("DB_PASSWORD", "")
        if not clave:
            return 503, {"mensaje": "El servidor no tiene configurada la variable DB_PASSWORD"}
        try:
            vencida = abs(time.time() - int(tiempo)) > VIGENCIA_FIRMA_S
        except (TypeError, ValueError):
            vencida = True
        if vencida or not hmac.compare_digest(firmar(clave, tiempo, cuerpo), str(firma or "")):
            print(f"[AVISO] Cambio de configuración rechazado desde {quien}: firma inválida")
            return 403, {"mensaje": "Firma inválida: DB_PASSWORD no coincide con la del servidor "
                                    "o la hora de los PC está muy desfasada"}
        try:
            datos = json.loads(cuerpo.decode("utf-8"))
            nueva = validar(*(datos.get(c) for c in CLAVES))
        except (ValueError, TypeError, AttributeError) as error:
            return 400, {"mensaje": str(error) or "Datos inválidos"}
        self.aplicar(nueva, quien)
        return 200, {"ok": True, "config": self.obtener()}

    def aplicar(self, nueva, quien=""):
        with self._lock:
            anterior = self.actual
            self.actual = nueva
            self._guardar(nueva)
        print(f"[CONFIG] Cambio desde {quien}: cámara {nueva['url_camara']} | "
              f"umbral {nueva['umbral']} | {nueva['votos']} votos")
        if self.motor is not None:
            if nueva["url_camara"] != anterior["url_camara"]:
                print("[CONFIG] Nueva cámara: reconectando…")
            # configurar() solo reconecta si cambió la cámara; umbral y votos rigen al tiro
            self.motor.configurar(url=nueva["url_camara"], umbral=nueva["umbral"], votos=nueva["votos"])