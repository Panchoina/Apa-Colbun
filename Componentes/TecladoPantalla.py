# =====================================================================
# Componentes/TecladoPantalla.py — teclado en pantalla dibujado por la app.
#
# En modo kiosco el equipo táctil no tiene teclado y el teclado táctil de Windows puede no
# aparecer. Con este, el personal puede ingresar al panel (y cerrar la app) y escribir en
# todos los campos del panel. Escribe en `campo`: un Entry, un Spinbox o un Text.
#   Acceso   siempre visible (ver vista_admin_login en Vistas/Admin.py)
#   Panel    aparece al tocar un campo y se oculta al tocar otra cosa (ver _tocar_campo)
# =====================================================================
import tkinter as tk

# Las dos páginas tienen la misma forma: 4 filas de 11 teclas
LETRAS = ("1234567890?", "qwertyuiop¿", "asdfghjklñ:", "zxcvbnm,.-!")
SIMBOLOS = ("1234567890?", "\"#$%&/()=@+", "*'<>|{}[]\\^", "~;_`¡ü°…«»·")
TILDES = str.maketrans("aeiou", "áéíóú")
SIN_MAYUS, MAYUS_UNA, MAYUS_FIJA = range(3)         # ⇧: una letra; otra vez: fija; otra vez: no


class TecladoPantalla(tk.Frame):
    """`campos`: los campos donde se puede escribir (parte en el primero). `al_enviar`: qué
    hacer con ⏎ (None: lo mismo que Enter en un teclado físico). `fuente`: fuente de las
    teclas. `al_ocultar`: si se indica, agrega una tecla para ocultar el teclado."""

    def __init__(self, parent, campos, al_enviar, colores, fuente, al_ocultar=None):
        super().__init__(parent, bg=colores["BG"], padx=6, pady=6)
        self.campo, self.al_enviar, self.p, self.fuente = campos[0], al_enviar, colores, fuente
        self.mayus, self.simbolos, self.tilde = SIN_MAYUS, False, False
        for campo in campos:
            campo.bind("<FocusIn>", lambda e: setattr(self, "campo", e.widget), add="+")

        self._teclas = []                           # (botón, fila, columna) de las teclas de escribir
        for f, letras in enumerate(LETRAS):
            fila = self._fila()
            for c in range(len(letras)):
                b = self._tecla(fila, "", lambda f=f, c=c: self._pulsar(f, c))
                self._teclas.append((b, f, c))
        fila = self._fila()
        self._b_mayus = self._tecla(fila, "⇧", self._cambiar_mayus, 5)
        self._b_simbolos = self._tecla(fila, "", self._cambiar_simbolos, 5)
        self._b_tilde = self._tecla(fila, "á é", self._cambiar_tilde, 5)
        self._tecla(fila, " ", lambda: self._escribir(" "), 12)
        self._tecla(fila, "◀", lambda: self._mover(-1), repetir=True)
        self._tecla(fila, "▶", lambda: self._mover(1), repetir=True)
        self._tecla(fila, "⌫", self._borrar, 5, repetir=True)
        self._tecla(fila, "⏎", self._enviar, 5)
        if al_ocultar:
            self._tecla(fila, "▼", al_ocultar, 5)
        self._rotular()

    # ---------- Dibujo ----------
    def _fila(self):
        fila = tk.Frame(self, bg=self.p["BG"])
        fila.pack()
        return fila

    def _tecla(self, fila, texto, accion, ancho=4, repetir=False):
        p = self.p
        # takefocus=0: el cursor se queda en el campo donde se está escribiendo
        b = tk.Button(fila, text=texto, command=accion, width=ancho, font=self.fuente, takefocus=0,
                      bg=p["SURFACE"], fg=p["TEXT"], activebackground=p["HOVER"], activeforeground=p["TEXT"],
                      relief="flat", bd=0, highlightthickness=1, highlightbackground=p["BORDER"], pady=7)
        if repetir:                                 # al mantenerla presionada se repite
            b.configure(repeatdelay=450, repeatinterval=70)
        b.pack(side="left", padx=2, pady=2)
        return b

    def _letra(self, f, c):
        """Lo que escribe la tecla según la página, la tilde y las mayúsculas."""
        letra = (SIMBOLOS if self.simbolos else LETRAS)[f][c]
        if self.tilde:
            letra = letra.translate(TILDES)
        return letra.upper() if self.mayus else letra

    def _rotular(self):
        p = self.p
        for b, f, c in self._teclas:
            b.configure(text=self._letra(f, c))
        self._b_mayus.configure(text="⇪" if self.mayus == MAYUS_FIJA else "⇧")
        self._b_simbolos.configure(text="abc" if self.simbolos else "#+=")
        for b, marcada in ((self._b_mayus, self.mayus), (self._b_tilde, self.tilde)):
            b.configure(bg=p["ACCENT"] if marcada else p["SURFACE"], fg=p["ON_ACCENT"] if marcada else p["TEXT"])

    # ---------- Teclas especiales ----------
    def _cambiar_mayus(self):
        self.mayus = (self.mayus + 1) % 3
        self._rotular()

    def _cambiar_simbolos(self):
        self.simbolos, self.tilde = not self.simbolos, False
        self._rotular()

    def _cambiar_tilde(self):
        """La próxima vocal lleva tilde (muestra las vocales con tilde en sus teclas)."""
        self.tilde, self.simbolos = not self.tilde, False
        self._rotular()

    def _pulsar(self, f, c):
        self._escribir(self._letra(f, c))
        if self.tilde or self.mayus == MAYUS_UNA:   # solo valían para una letra
            self.tilde = False
            self.mayus = MAYUS_FIJA if self.mayus == MAYUS_FIJA else SIN_MAYUS
            self._rotular()

    # ---------- Escritura en el campo ----------
    def _es_texto(self):
        return isinstance(self.campo, tk.Text)      # cuadro de varias líneas

    def _borrar_seleccion(self):
        try:
            self.campo.delete("sel.first", "sel.last")
            return True
        except tk.TclError:
            return False                            # no había nada seleccionado

    def _mostrar_cursor(self):
        """Desplaza el contenido del campo para que se vea lo que se escribe."""
        if self._es_texto():
            self.campo.see("insert")
        else:
            try:
                self.campo.tk.call("ttk::entry::See", self.campo, "insert")
            except tk.TclError:
                pass

    def _escribir(self, letra):
        self._borrar_seleccion()
        self.campo.insert("insert", letra)
        self._mostrar_cursor()

    def _borrar(self):
        if not self._borrar_seleccion():
            if self._es_texto():
                if self.campo.compare("insert", ">", "1.0"):
                    self.campo.delete("insert-1c")
            elif self.campo.index("insert"):
                self.campo.delete(self.campo.index("insert") - 1)
        self._mostrar_cursor()

    def _mover(self, paso):
        if self._es_texto():
            self.campo.tag_remove("sel", "1.0", "end")
            self.campo.mark_set("insert", f"insert{paso:+d}c")
        else:
            self.campo.selection_clear()
            self.campo.icursor(max(0, self.campo.index("insert") + paso))
        self._mostrar_cursor()

    def _enviar(self):
        if self.al_enviar:
            self.al_enviar()
        elif self._es_texto():
            self._escribir("\n")
        else:
            self.campo.focus_force()
            self.campo.event_generate("<Return>")
