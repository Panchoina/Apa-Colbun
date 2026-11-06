# =====================================================================
# Vistas — las pantallas de la aplicación.
#
# Cada archivo define una clase con los métodos de una pantalla. PanelAves
# (Interfaz.py) hereda de todas, así que dentro de cualquier vista `self` es la
# aplicación completa. Para agregar una pantalla nueva:
#   1) crear Vistas/MiPantalla.py con una clase que tenga un método vista_mipantalla(self),
#   2) agregar la clase a la lista de herencia de PanelAves en Interfaz.py,
#   3) abrirla con self.ir("mipantalla").
#
#   Diseno.py          bloques compartidos (encabezado, botones, tarjetas, banda de título)
#   Narracion.py       lo que dice el narrador de voz
#   Pasaporte.py       sellos del visitante, animación del sello, confeti y reinicio por inactividad
#   Inicio.py          grilla de aves
#   Detalle.py         ficha de un ave
#   Trivia.py          trivia de 5 preguntas
#   AvesHoy.py         avistamientos del día
#   EnVivo.py          cámara en vivo
#   Configuracion.py   preferencias del visitante
#   Admin.py           panel del personal
# =====================================================================
