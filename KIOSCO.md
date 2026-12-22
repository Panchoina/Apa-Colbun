# Modo kiosco (prueba P-10)

Que el visitante no pueda salir de la app en el equipo táctil. Tiene dos partes: lo que hace
la app y lo que hay que dejar configurado una vez en Windows.

## 1. Abrir la app

| Dónde | Cómo | Resultado |
|---|---|---|
| Equipo táctil | doble clic en `Iniciar_Kiosco.bat` | pantalla completa y bloqueada |
| PC de desarrollo | `python Interfaz.py` | ventana normal, sin bloqueos |

En modo kiosco la app bloquea Alt+F4, Alt+Tab, Alt+Esc, Alt+Espacio, Ctrl+Esc, Ctrl+Shift+Esc y la
tecla Windows con todas sus combinaciones. También ignora F11 y Esc, pide a Windows desactivar los
gestos de borde y, si algo la tapa o la minimiza, vuelve adelante en cerca de un segundo. No cambia
la configuración de Windows: al cerrarla, los atajos vuelven.

**Cerrarla (personal):** Configuración → Zona del personal → ingresar → "Cerrar aplicación". El acceso
muestra un teclado en pantalla. Dentro del panel, el teclado aparece al tocar un campo y se oculta
con ▼ o al tocar otra cosa; "á é" pone tilde a la próxima vocal y ⇧ dos veces deja las mayúsculas
fijas. El panel se cierra solo tras 10 minutos sin uso
(`INACTIVIDAD_PANEL_S` en `Config.py`) y se pierde lo que no se haya guardado.

**Si no hay conexión con la base de datos** no se puede ingresar al panel. En ese caso: conectar un
teclado, Ctrl+Alt+Supr → Cerrar sesión, o reiniciar el equipo.

### Dos pantallas (app en la táctil, cámara en la otra)

Con dos pantallas en modo "Extender" (Windows + P, antes de abrir el kiosco), la app ocupa la pantalla
principal de Windows y la otra queda para la cámara. No hay que mover ventanas.

- **La cámara se ve al tocar su botón** y se cierra tocándolo otra vez o tras 3 minutos sin uso. Mientras
  tanto, la segunda pantalla muestra el logo.
- **Para que se vea siempre:** Zona del personal → Servidor y detección → Pantallas → "Cámara siempre visible".
- **Si quedaron al revés:** en ese mismo lugar, "Intercambiar pantallas". También sirve marcar la táctil
  como pantalla principal en Windows (Configuración → Sistema → Pantalla).
- Los dos ajustes quedan en `pantallas.json`. Si se borra ese archivo, vuelven a los iniciales.
- Si se desconecta una pantalla, la app sigue en la que queda; al reconectarla, se acomoda sola.
- Con una sola pantalla, la cámara ocupa toda la pantalla y se cierra con "Volver".

## 2. Configurar Windows (solo en el equipo táctil)

Los gestos de 3 y 4 dedos los maneja Windows, no la app. Estos pasos son los mismos en Home y Pro.

1. **Gestos de 3 y 4 dedos** (cambiar de app, minimizar). Con la misma cuenta de Windows que usará el
   kiosco: Configuración → Bluetooth y dispositivos → Entrada táctil → desactivar "Gestos táctiles de
   tres y cuatro dedos".
2. **Gestos de borde.** En esa misma página, desactivar los deslizamientos desde el borde izquierdo y
   derecho, si aparecen. Después, doble clic en `Gestos_Bloquear.reg` (pide permiso de administrador).
3. **Teclas especiales.** Configuración → Accesibilidad → Teclado → desactivar el método abreviado de
   Teclas especiales (evita el aviso al presionar Shift cinco veces).
4. **Reiniciar** el equipo.
5. **Inicio automático** (opcional): Win+R → `shell:startup` → poner ahí un acceso directo a
   `Iniciar_Kiosco.bat`, con "Ejecutar: Minimizada" en sus propiedades.
6. **Con dos pantallas:** Configuración → Personalización → Barra de tareas → Comportamientos →
   desactivar que la barra se muestre en todas las pantallas. Si la táctil responde en la pantalla
   equivocada: Panel de control → Configuración de Tablet PC → Configurar.
7. **Dejar el equipo sin teclado físico** y con el botón de encendido fuera del alcance.

**Para revertir:** volver a activar las opciones de los pasos 1 a 3, doble clic en
`Gestos_Restaurar.reg`, borrar el acceso directo del paso 5 y reiniciar.

## 3. Lo que no se puede bloquear

**Ctrl+Alt+Supr:** Windows no permite que una app lo bloquee. Por eso el equipo debe quedar sin
teclado. Bloquearlo exige Keyboard Filter, que solo existe en Windows Enterprise, Education e IoT.

**Kiosco propio de Windows (Acceso asignado):** está en Pro, pero no en Home, y su modo de una sola app
solo acepta apps UWP o Microsoft Edge, no una app de Python. Shell Launcher sí la aceptaría, pero
exige Enterprise o Education.

## 4. Prueba P-10 en el equipo táctil

| Intento | Esperado | Resultado |
|---|---|---|
| Alt+F4, Alt+Tab, tecla Windows, Win+D, Ctrl+Esc, Ctrl+Shift+Esc | no pasa nada | |
| Deslizar 3 y 4 dedos: arriba, abajo, izquierda, derecha | no cambia ni se minimiza | |
| Deslizar 1 dedo desde cada uno de los 4 bordes | no aparece nada de Windows | |
| Lo mismo con la cámara en vivo abierta | igual | |
| Dos pantallas: tocar el botón de la cámara y seguir usando la app | la cámara se ve en la otra; la app no se tapa | |
| Dos pantallas: desconectar y reconectar la segunda | la app sigue y luego se acomoda sola | |
| Desplazar listas con 1 dedo | funciona como antes | |
| Personal: editar un ave y guardar con el teclado en pantalla | se guarda con tildes y el teclado no tapa el campo | |
| Personal: ingresar con el teclado en pantalla y cerrar la app | se cierra y los atajos vuelven | |

## Fuentes

- Gestos de 3 y 4 dedos: https://learn.microsoft.com/en-us/troubleshoot/windows/win32/finger3or4-touch-interaction-no-longer-works
- Gestos de borde (política): https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-lockdown
  Microsoft la documenta para Pro y superiores. Que el registro funcione también en Home lo indica
  https://www.elevenforum.com/posts/72742/ (no es de Microsoft): por eso hay que comprobarlo.
- Gestos de borde desde la app: https://learn.microsoft.com/en-us/windows/win32/properties/props-system-edgegesture-disabletouchwhenfullscreen
- Acceso asignado: https://learn.microsoft.com/en-us/windows/configuration/assigned-access/overview
- Keyboard Filter: https://learn.microsoft.com/windows/configuration/keyboard-filter
