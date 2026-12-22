# =====================================================================
# Componentes/Kiosco.py — modo kiosco: que el visitante no pueda salir de la app.
#
# Se activa SOLO al abrir la app con:   python Interfaz.py --kiosco
# (lo hace Iniciar_Kiosco.bat). Sin --kiosco la app funciona como siempre, con su
# ventana normal: así se sigue desarrollando sin bloqueos.
#
# Qué hace mientras la app está abierta (al cerrarla todo vuelve a la normalidad;
# aquí no se cambia ninguna configuración de Windows):
#   * BloqueoTeclado   descarta Alt+F4, Alt+Tab, Alt+Esc, Alt+Espacio, Ctrl+Esc,
#                      Ctrl+Shift+Esc y la tecla Windows (con todas sus combinaciones)
#   * sin_gestos_de_borde   pide a Windows ignorar los deslizamientos desde los bordes
#                      mientras esa ventana esté en pantalla completa
#   * en_primer_plano  dice si la ventana activa es de esta app (Interfaz.py la revisa
#                      cada segundo y, si no lo es, vuelve a poner la app delante)
#   * pantallas        qué pantallas hay conectadas. Con dos, la app va en la principal de
#                      Windows y la cámara en la otra; se intercambian desde el panel y queda
#                      guardado en pantallas.json (leer_ajustes / guardar_ajustes)
#
# Qué NO se puede hacer desde un programa (se configura en Windows, ver KIOSCO.md):
#   * los gestos de 3 y 4 dedos (cambiar de app, minimizar, cambiar de escritorio)
#   * Ctrl+Alt+Supr: Windows no deja que ninguna app lo bloquee
#
# En Linux/Mac las funciones no hacen nada (solo existe el bloqueo en Windows).
# =====================================================================
import json
import os
import sys
import threading

ES_WINDOWS = sys.platform == "win32"
# Cada cuánto se vuelve a instalar el bloqueo del teclado. Windows lo quita sin avisar
# si alguna vez el programa tarda demasiado en responder.
REINSTALAR_MS = 30000
ARCHIVO_PANTALLAS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pantallas.json")
# intercambiar: la app en la segunda pantalla y la cámara en la principal
# camara_siempre: con dos pantallas, la cámara está siempre visible (si no, al tocar su botón)
AJUSTES_INICIALES = {"intercambiar": False, "camara_siempre": False}

# Códigos de tecla de Windows (virtual-key codes)
VK_TAB, VK_ESC, VK_ESPACIO, VK_F4, VK_CONTROL, VK_ALT = 0x09, 0x1B, 0x20, 0x73, 0x11, 0x12
VK_WINDOWS = (0x5B, 0x5C)                   # izquierda y derecha


def debe_bloquearse(tecla, alt, ctrl):
    """True si esa tecla, con Alt o Ctrl presionados o no, permitiría salir de la app."""
    if tecla in VK_WINDOWS:
        return True                         # sin ella tampoco existen Win+D, Win+Tab, Win+L…
    if alt and tecla in (VK_TAB, VK_F4, VK_ESC, VK_ESPACIO):
        return True
    return ctrl and tecla == VK_ESC         # Ctrl+Esc (Inicio) y Ctrl+Shift+Esc (Administrador de tareas)


def leer_ajustes():
    """Ajustes de las pantallas (los iniciales si el archivo no existe o está dañado)."""
    ajustes = dict(AJUSTES_INICIALES)
    try:
        with open(ARCHIVO_PANTALLAS, encoding="utf-8") as archivo:
            guardado = json.load(archivo)
        ajustes.update({c: bool(guardado[c]) for c in ajustes if c in guardado})
    except (OSError, ValueError, TypeError):
        pass
    return ajustes


def guardar_ajustes(ajustes):
    with open(ARCHIVO_PANTALLAS, "w", encoding="utf-8") as archivo:
        json.dump(ajustes, archivo, ensure_ascii=False, indent=2)


def repartir(lista, intercambiar):
    """(pantalla de la app, pantalla de la cámara) según las pantallas conectadas. Con una
    sola, la de la cámara es None. Cada pantalla es (x, y, ancho, alto, es_principal)."""
    if len(lista) < 2:
        return (lista[0] if lista else None), None
    app, camara = lista[0], lista[1]
    return (camara, app) if intercambiar else (app, camara)


if ES_WINDOWS:
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _shell32 = ctypes.WinDLL("shell32", use_last_error=True)

    WH_KEYBOARD_LL, WM_QUIT, WM_TIMER = 13, 0x0012, 0x0113
    LLKHF_ALTDOWN = 0x20
    LRESULT = ctypes.c_ssize_t

    class _Tecla(ctypes.Structure):                 # KBDLLHOOKSTRUCT
        _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_void_p)]

    class _GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]

    class _PropertyKey(ctypes.Structure):
        _fields_ = [("fmtid", _GUID), ("pid", wintypes.DWORD)]

    class _PropVariant(ctypes.Structure):           # solo se usa con un valor booleano
        _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                    ("r3", ctypes.c_ushort), ("boolVal", ctypes.c_short), ("relleno", ctypes.c_ubyte * 14)]

    class _InfoMonitor(ctypes.Structure):           # MONITORINFO
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    _FuncionMonitor = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                         ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    _user32.EnumDisplayMonitors.argtypes = (wintypes.HDC, ctypes.c_void_p, _FuncionMonitor, wintypes.LPARAM)
    _user32.GetMonitorInfoW.argtypes = (wintypes.HMONITOR, ctypes.POINTER(_InfoMonitor))

    _FuncionGancho = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    _user32.SetWindowsHookExW.argtypes = (ctypes.c_int, _FuncionGancho, wintypes.HINSTANCE, wintypes.DWORD)
    _user32.SetWindowsHookExW.restype = ctypes.c_void_p
    _user32.CallNextHookEx.argtypes = (ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    _user32.CallNextHookEx.restype = LRESULT
    _user32.UnhookWindowsHookEx.argtypes = (ctypes.c_void_p,)
    _user32.SetTimer.argtypes = (wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p)
    _user32.SetTimer.restype = ctypes.c_size_t
    _user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
    _user32.PostThreadMessageW.argtypes = (wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    _user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
    _user32.GetAsyncKeyState.restype = ctypes.c_short
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    _kernel32.GetModuleHandleW.argtypes = (wintypes.LPCWSTR,)
    _kernel32.GetModuleHandleW.restype = wintypes.HMODULE


class BloqueoTeclado:
    """Descarta los atajos de salida antes de que lleguen a Windows. Corre en su propio
    hilo para responder al instante aunque la interfaz esté ocupada."""

    def __init__(self):
        self.activo = False
        self._id_hilo = None
        self._listo = threading.Event()

    def iniciar(self):
        """Activa el bloqueo. Devuelve True si quedó funcionando."""
        if not ES_WINDOWS:
            print("[AVISO] El bloqueo de atajos solo funciona en Windows")
            return False
        threading.Thread(target=self._trabajo, daemon=True, name="BloqueoTeclado").start()
        self._listo.wait(5)
        print("[OK] Modo kiosco: atajos de Windows bloqueados" if self.activo
              else "[ERROR] Modo kiosco: no se pudo bloquear los atajos de Windows")
        return self.activo

    def detener(self):
        """Quita el bloqueo (también se quita solo si el programa termina por un error)."""
        if self._id_hilo and self.activo:
            _user32.PostThreadMessageW(self._id_hilo, WM_QUIT, 0, 0)
        self.activo = False

    def _trabajo(self):
        def al_teclear(codigo, wparam, lparam):
            if codigo == 0:                                 # HC_ACTION: es una tecla de verdad
                dato = ctypes.cast(lparam, ctypes.POINTER(_Tecla)).contents
                ctrl = bool(_user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
                alt = bool(dato.flags & LLKHF_ALTDOWN or _user32.GetAsyncKeyState(VK_ALT) & 0x8000)
                if debe_bloquearse(dato.vkCode, alt, ctrl):
                    return 1                                # descartada: nadie más la recibe
            return _user32.CallNextHookEx(None, codigo, wparam, lparam)

        funcion = _FuncionGancho(al_teclear)                # la referencia debe vivir mientras se use

        def instalar():
            return _user32.SetWindowsHookExW(WH_KEYBOARD_LL, funcion, _kernel32.GetModuleHandleW(None), 0)

        gancho = instalar()
        self._id_hilo = _kernel32.GetCurrentThreadId()
        self.activo = bool(gancho)
        self._listo.set()
        if not gancho:
            return
        _user32.SetTimer(None, 0, REINSTALAR_MS, None)
        mensaje = wintypes.MSG()
        while _user32.GetMessageW(ctypes.byref(mensaje), None, 0, 0) > 0:
            if mensaje.message == WM_TIMER:                 # primero el nuevo: nunca queda sin bloqueo
                nuevo = instalar()
                if nuevo:
                    _user32.UnhookWindowsHookEx(gancho)
                    gancho = nuevo
        _user32.UnhookWindowsHookEx(gancho)


def pantallas():
    """Pantallas conectadas: [(x, y, ancho, alto, es_principal)], primero la principal y luego
    de izquierda a derecha. x e y pueden ser negativos. En modo "Duplicar" cuentan como una."""
    if not ES_WINDOWS:
        return []
    lista = []

    def agregar(monitor, _dc, _rect, _dato):
        info = _InfoMonitor(cbSize=ctypes.sizeof(_InfoMonitor))
        if _user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            r = info.rcMonitor
            lista.append((r.left, r.top, r.right - r.left, r.bottom - r.top, bool(info.dwFlags & 1)))
        return True

    _user32.EnumDisplayMonitors(None, None, _FuncionMonitor(agregar), 0)
    return sorted(lista, key=lambda p: (not p[4], p[0], p[1]))


def sin_gestos_de_borde(ventana):
    """Desactiva los gestos desde los bordes de la pantalla táctil mientras `ventana` (de
    Tkinter) esté en pantalla completa. Usa la propiedad de Windows
    System.EdgeGesture.DisableTouchWhenFullscreen. Devuelve True si Windows la aceptó."""
    if not ES_WINDOWS:
        return False
    try:
        ventana.update_idletasks()
        hwnd = wintypes.HWND(int(ventana.wm_frame(), 16))
        iid = _GUID(0x886D8EEB, 0x8CF2, 0x4446, (ctypes.c_ubyte * 8)(0x8D, 0x02, 0xCD, 0xBA, 0x1D, 0xBD, 0xCF, 0x99))
        clave = _PropertyKey(_GUID(0x32CE38B2, 0x2C9A, 0x41B1, (ctypes.c_ubyte * 8)(
            0x9B, 0xC5, 0xB3, 0x78, 0x43, 0x94, 0xAA, 0x44)), 2)
        valor = _PropVariant(vt=11, boolVal=-1)             # VT_BOOL, VARIANT_TRUE
        almacen = ctypes.c_void_p()
        obtener = _shell32.SHGetPropertyStoreForWindow
        obtener.argtypes = (wintypes.HWND, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))
        obtener.restype = ctypes.c_long
        if obtener(hwnd, ctypes.byref(iid), ctypes.byref(almacen)) != 0 or not almacen:
            return False
        # Métodos de IPropertyStore por su posición: 2 Release, 6 SetValue, 7 Commit
        tabla = ctypes.cast(almacen, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        poner = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(_PropertyKey),
                                   ctypes.POINTER(_PropVariant))(tabla[6])
        guardar = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(tabla[7])
        soltar = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(tabla[2])
        try:
            bien = poner(almacen, ctypes.byref(clave), ctypes.byref(valor)) == 0
            guardar(almacen)
            return bien
        finally:
            soltar(almacen)
    except Exception as error:
        print(f"[AVISO] No se pudieron desactivar los gestos de borde: {error}")
        return False


def en_primer_plano():
    """True si la ventana activa de Windows es de esta app (o si no se puede saber)."""
    if not ES_WINDOWS:
        return True
    ventana = _user32.GetForegroundWindow()
    if not ventana:
        return True                                         # Windows está cambiando de ventana
    proceso = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(ventana, ctypes.byref(proceso))
    return proceso.value == os.getpid()
