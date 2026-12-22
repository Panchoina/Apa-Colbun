# Aves del Parque Angostura (APA)

Sistema de avistamiento de aves para el Parque Angostura de Colbún. Una cámara apunta al humedal, un modelo YOLO reconoce las aves en el video y los visitantes las descubren en una pantalla táctil: ven qué aves aparecieron hoy, escuchan su canto, leen su ficha y responden una trivia.

Proyecto de Título, INACAP.

## Cómo funciona

El sistema son **dos programas**, pensados para dos computadores en la misma red. Cada uno vive en su propia rama de este repositorio.

| | Servidor | Cliente |
|---|---|---|
| **Rama** | [`servidor`](https://github.com/Panchoina/Apa-Colbun/tree/servidor) | [`interfaz`](https://github.com/Panchoina/Apa-Colbun/tree/interfaz) |
| **Programa** | `Detector.py` | `Interfaz.py` |
| **Qué hace** | Lee la cámara, detecta las aves, guarda los avistamientos y transmite el video | Muestra la aplicación al visitante y el panel al personal |
| **Equipo** | NVIDIA Jetson (Ubuntu) o PC con Windows/Linux, idealmente con GPU NVIDIA | PC con Windows y pantalla táctil; no necesita GPU |

```mermaid
flowchart LR
    CAM[Cámara IP] -->|video| DET
    subgraph S [PC servidor]
        DET[Detector.py<br>YOLO]
        DB[(PostgreSQL)]
        DET -->|avistamiento y foto| DB
    end
    subgraph C [PC cliente]
        APP[Interfaz.py]
    end
    DB <-->|puerto 5432<br>avistamientos y textos| APP
    DET -->|puerto 8090<br>video y estado| APP
    APP -->|puerto 8090<br>ajustes de detección| DET
```

1. El servidor analiza el video y cuenta cuántas veces ve cada especie durante 5 segundos.
2. Si la especie más vista llega a 5 votos, guarda el avistamiento con su mejor foto. Después espera 10 segundos antes de volver a contar.
3. El cliente revisa la base de datos cada 3 segundos y muestra una tarjeta de "Nuevo avistamiento" si la ventana de la cámara está abierta. "Aves de hoy" se actualiza sola.

Si algo falla, la aplicación sigue funcionando:

- **Sin cámara:** el servidor transmite su video de respaldo, si lo tiene, e intenta reconectarse. Ese video no se analiza, así que no genera avistamientos falsos.
- **Sin servidor de video:** el cliente muestra su propio video de respaldo, si lo tiene.
- **Sin base de datos:** el cliente usa las fichas incluidas en el código. No se puede entrar al panel del personal.

## Qué ofrece la aplicación

**Para el visitante** (sin iniciar sesión)

- **Fichas** de 8 especies con foto, canto, hábitat, alimentación, estado de conservación y un dato curioso.
- **Aves de hoy:** especies vistas, cantidad de avistamientos y hora con más actividad. También por semana, mes y año.
- **Cámara en vivo** en una ventana aparte.
- **Trivia:** 5 preguntas al azar de un total de 10 por ave.
- **Pasaporte del humedal:** con 4 respuestas correctas se gana el sello del ave. Se borra con "Nuevo visitante" o tras 3 minutos sin uso.
- **Español e inglés.**
- **Accesibilidad:** narrador con voz de mujer o de hombre, tres tamaños de texto, alto contraste, tema oscuro y subtítulos de sonido.

**Para el personal** (Configuración → Zona del personal, con usuario y contraseña)

- Editar textos, foto, canto y estado de conservación de cada ave, o dejarla inactiva.
- Traducir los textos del español al inglés sin internet, y volver a los originales.
- Cambiar la IP del servidor, la cámara, el umbral de confianza y los votos necesarios, sin reiniciar nada.

## Especies

| ID | Ave | Nombre científico | Clase en el modelo |
|---|---|---|---|
| 1 | Tagua común | *Fulica armillata* | `Tagua comun` |
| 2 | Cisne de cuello negro | *Cygnus melancoryphus* | `Cisne de cuello negro` |
| 3 | Gaviota de Franklin | *Leucophaeus pipixcan* | `Gaviota de Frankling` |
| 4 | Huala | *Podiceps major* | `Huala` |
| 5 | Pato cuchara | *Spatula platalea* | `Pato Cuchara` |
| 6 | Pato jergón | *Anas georgica* | `Pato Jergon` |
| 7 | Pato rana de pico delgado | *Oxyura vittata* | `pato rana pico delgado` |
| 8 | Yeco | *Nannopterum brasilianum* | `Yeco` |

Los nombres de clase deben quedar **idénticos** a los del modelo `best.pt`, incluidas sus faltas de ortografía. Están en `CLASES_AVE`, repetidos en dos archivos: `Negocio/Registro.py` (servidor) y `Negocio/Historial.py` (cliente).

## Instalación

Se necesita Python 3 con `pip` en los dos equipos, y PostgreSQL en el servidor.

### 1. Base de datos

Crear en PostgreSQL una base llamada `APA` con estas tablas:

| Tabla | Contenido |
|---|---|
| `familia` | Familias de aves |
| `ave` | Nombre científico, familia, estado de conservación (código UICN), foto, canto y si está activa |
| `idioma` | Idiomas disponibles (`es`, `en`) |
| `ave_texto` | Nombre, descripción, dato curioso, hábitat y dieta de cada ave, por idioma |
| `tiempo` | Fecha y hora de cada avistamiento |
| `historial` | Avistamientos: ave, fecha, confianza y foto |
| `usuario` | Personal del panel: nombre, hash bcrypt de la contraseña, rol y si está activo |

> **Importante:** los scripts SQL que crean estas tablas y cargan las aves todavía no están en el repositorio. Hay que pedirlos al equipo. Las aves deben insertarse en el orden de la tabla de especies, porque el programa usa esos ID.

Para que el cliente se conecte desde otro PC, PostgreSQL debe aceptar conexiones de la red local (`listen_addresses` en `postgresql.conf` y una regla en `pg_hba.conf`). El firewall del servidor debe permitir los puertos **5432** y **8090**, solo dentro de esa red.

### 2. Variables de entorno

Se definen en los **dos** equipos. La contraseña nunca se escribe en el código.

| Variable | Obligatoria | Valor por defecto |
|---|---|---|
| `DB_PASSWORD` | Sí | |
| `DB_HOST` | No | `localhost` |
| `DB_PORT` | No | `5432` |
| `DB_NAME` | No | `APA` |
| `DB_USER` | No | `postgres` |

En Windows se guarda una vez, y luego se abre una terminal nueva:

```powershell
setx DB_PASSWORD "la_contraseña"
```

`DB_PASSWORD` debe ser la misma en ambos equipos: también firma los cambios de detección que el panel envía al servidor. Por eso conviene que los dos relojes estén en hora.

### 3. Servidor

```powershell
git clone -b servidor https://github.com/Panchoina/Apa-Colbun.git servidor
cd servidor
pip install -r requirements.txt
python Detector.py
```

Se detiene con `Ctrl+C`. En Windows, `Iniciar_Detector.bat` lo vuelve a abrir si se cae.

Antes de usarlo, revisar en `Config.py` la dirección de la cámara (`URL_CAMARA`). Para aprovechar la GPU, `requirements.txt` explica qué versión de PyTorch instalar en un PC con NVIDIA y cómo convertir el modelo a TensorRT en la Jetson.

### 4. Cliente

```powershell
git clone -b interfaz https://github.com/Panchoina/Apa-Colbun.git cliente
cd cliente
pip install -r requirements.txt
python Interfaz.py
```

Crear el primer usuario del personal (la contraseña se pide al ejecutarlo, mínimo 8 caracteres):

```powershell
python -m Negocio.Usuarios nombre administrador
```

Los roles son `guia` y `administrador`. Hoy los dos tienen acceso al mismo panel. El mismo comando cambia la contraseña de un usuario existente.

Por último, indicar dónde está el servidor. Para poder entrar al panel la primera vez, el cliente ya debe llegar a la base de datos: definir `DB_HOST` con la IP del servidor. Después se puede cambiar desde Zona del personal → Servidor y detección.

### Opcionales del cliente

- **Traductor:** `python -m Negocio.Traductor` descarga los modelos una sola vez (cerca de 170 MB). Solo hace falta en el PC donde se editan las aves.
- **Audios del narrador:** `python pregenerar_audios.py` los deja listos en `Style/Voz/`. Sin ellos, cada frase nueva se genera la primera vez que se usa. Si Kokoro no está instalado, se usa la voz de Windows.
- **Video de respaldo:** guardar un video como `Aves4K.mp4` junto a `Config.py`, en el cliente y en el servidor. No se sube a GitHub por su tamaño.

## Modo kiosco

Para el equipo táctil del parque, abrir `Iniciar_Kiosco.bat` o ejecutar:

```powershell
python Interfaz.py --kiosco
```

La aplicación queda en pantalla completa y bloquea los atajos para salir. El personal la cierra desde su panel. Con dos pantallas, la aplicación va en una y la cámara en la otra.

El bloqueo solo funciona en Windows y requiere configurar el equipo una vez. Los pasos están en [`KIOSCO.md`](https://github.com/Panchoina/Apa-Colbun/blob/interfaz/KIOSCO.md).

## Ajustes principales

**Servidor, `Config.py`**

| Ajuste | Valor | Significado |
|---|---|---|
| `UMBRAL_CONFIANZA` | 0.70 | Confianza mínima para contar una detección |
| `DURACION_VOTACION` | 5 s | Cuánto dura cada votación |
| `VOTOS_MINIMOS` | 5 | Votos necesarios para confirmar un ave |
| `INTERVALO_REGISTRO` | 10 s | Pausa después de cada avistamiento |
| `DETECCIONES_POR_SEGUNDO` | 10 | Cuadros analizados por segundo |
| `PUERTO_VIDEO` | 8090 | Puerto del video y los ajustes |

La cámara, el umbral y los votos también se cambian desde el panel. Quedan guardados en `config_deteccion.json`.

**Cliente, `Config.py`**

| Ajuste | Valor | Significado |
|---|---|---|
| `REVISION_AVISTAMIENTOS_S` | 3 s | Cada cuánto busca avistamientos nuevos |
| `INTERVALO_CARRUSEL_MIN` | 1 min | Separación mínima entre las fotos de hoy en la ficha. Es un valor de prueba: **en producción debe ser 60** |
| `SELLO_MIN_ACIERTOS` | 4 | Aciertos para ganar un sello |
| `INACTIVIDAD_REINICIO_S` | 180 s | Tiempo sin uso para empezar con otro visitante |
| `INACTIVIDAD_PANEL_S` | 600 s | Tiempo sin uso para cerrar el panel, en modo kiosco |

## Estructura del código

**Rama `servidor`**

```
Detector.py               programa principal
Config.py                 cámara, modelo y votación
best.pt                   modelo YOLO entrenado con las 8 especies
Iniciar_Detector.bat      arranque con reinicio automático en Windows
Componentes/              cámara, transmisión del video y ajustes remotos
Negocio/                  conexión a la base y registro de avistamientos
```

**Rama `interfaz`**

```
Interfaz.py               programa principal: ventana, navegación y tareas
Config.py                 rutas y valores ajustables
Estilo.py                 paletas de color y fuentes
Vistas/                   una clase por pantalla
Componentes/              narrador, video, avistamientos, kiosco, efectos y controles
Negocio/                  base de datos, aves, historial, trivia, usuarios y traductor
Idiomas/                  textos de la interfaz en español e inglés
Style/                    logos, fotos, cantos y voces
pregenerar_audios.py      genera los audios del narrador
KIOSCO.md                 configuración del equipo táctil
```

Para agregar una pantalla, ver `Vistas/__init__.py`. Para agregar un idioma, ver `Idiomas/__init__.py`.

**Tecnologías:** Python, Tkinter con ttkbootstrap, Pillow, OpenCV, Ultralytics YOLO, PostgreSQL con psycopg, pygame, Kokoro TTS y Argos Translate.

## Ramas

| Rama | Estado |
|---|---|
| `servidor` | Versión actual del detector |
| `interfaz` | Versión actual de la aplicación |
| `main` | Versión anterior, con detección e interfaz en un solo programa |
| `Cliente---InterfazTTK` | Versión anterior del cliente |
| `separar-deteccion` | Primer prototipo de la separación en dos programas |

Los comentarios del código que hablan de las carpetas `servidor/` y `cliente/` se refieren a las dos primeras ramas.

## Problemas frecuentes

| Qué pasa | Qué revisar |
|---|---|
| "Servidor sin conexión" en la cámara | Que `Detector.py` esté abierto, la IP del servidor y el puerto 8090 |
| "Video grabado · cámara sin conexión" | Que la cámara esté encendida y su dirección sea correcta en Servidor y detección |
| No se puede entrar al panel | Que PostgreSQL esté encendido, la IP del servidor y `DB_PASSWORD` |
| "Falta la tabla de usuarios" | Que la base tenga la tabla `usuario` |
| El servidor rechaza los ajustes del panel | Que `DB_PASSWORD` sea igual en los dos equipos y que sus relojes estén en hora |
| El botón de traducir dice "Traductor no instalado" | Instalar `argostranslate` y descargar los modelos |

## Equipo

- [Panchoina](https://github.com/Panchoina)
- [RobertoMardones](https://github.com/RobertoMardones)
- [el-tuetue](https://github.com/el-tuetue)
