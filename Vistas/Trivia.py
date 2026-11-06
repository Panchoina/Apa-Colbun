# =====================================================================
# Vistas/Trivia.py — trivia de 5 preguntas sobre un ave.
#
# Contiene: sorteo de preguntas, respuestas, puntaje final y el sello del pasaporte.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import random
import tkinter as tk

from Config import SELLO_MIN_ACIERTOS


class VistaTrivia:
    # ---------- vista: trivia ----------
    """Trivia de 5 preguntas sacadas al azar de una piscina de 10 por ave."""

    @staticmethod
    def _sorteo(todas, vistas, n=5):
        """Elige n preguntas al azar de la piscina (sin repetir las ya vistas si es posible)
        y mezcla el orden de las opciones."""
        nuevas = [i for i in range(len(todas)) if i not in vistas]
        if len(nuevas) < n:                         # ya se vieron casi todas: se empieza de nuevo
            vistas.clear()
            nuevas = list(range(len(todas)))
        elegidas = random.sample(nuevas, min(n, len(nuevas)))
        vistas.update(elegidas)
        resultado = []
        for i in elegidas:
            q = todas[i]
            # Se mezclan las opciones y se recalcula cuál es la correcta en el nuevo orden
            orden = random.sample(range(len(q["options"])), len(q["options"]))
            resultado.append({"q": q["q"], "options": [q["options"][k] for k in orden],
                              "answer": orden.index(q["answer"]), "why": q["why"]})
        return resultado

    def vista_trivia(self):
        p, ave = self.p, self.ave_actual
        # El progreso vive en self.trivia: así sobrevive si la pantalla se rearma
        # (por ejemplo al cambiar el tamaño de la ventana). `vistas` evita repetir preguntas.
        if self.trivia is None:
            vistas = set()
            self.trivia = {"i": 0, "aciertos": 0, "respondida": False, "vistas": vistas,
                           "preguntas": self._sorteo(ave["trivia"], vistas)}
        st = self.trivia
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=18)
        pagina.pack(fill="both", expand=True)
        self.boton(pagina, self.t("back_to_bird"), lambda: self.ir("ave", ave), "suave",
                   tam=10).pack(anchor="w", pady=(0, 14))
        tarjeta = tk.Frame(pagina, bg=p["SURFACE"], highlightthickness=1,
                           highlightbackground=p["BORDER"], padx=36, pady=28)
        tarjeta.pack(anchor="n")
        ancho_texto = max(380, min(700, self.app.winfo_width() - 200))   # ancho para partir líneas

        def etiqueta(texto, tam, bold=False, color=None, **kw):
            return tk.Label(tarjeta, text=texto, bg=p["SURFACE"], fg=color or p["TEXT"],
                            font=self.f(tam, bold), wraplength=ancho_texto, justify="left",
                            anchor="w", **kw)

        # ---------- Una pregunta: encabezado, barra de avance, enunciado y opciones ----------
        def mostrar_pregunta():
            for hijo in tarjeta.winfo_children():
                hijo.destroy()
            if st["i"] >= len(st["preguntas"]):
                return mostrar_resultado()
            q = st["preguntas"][st["i"]]
            st["respondida"] = False
            etiqueta(f"{self.t('quiz_for')} · {ave['nombre'].upper()}", 10, True,
                     p["MUTED"]).pack(anchor="w")
            etiqueta(f"{self.t('question_of')} {st['i'] + 1} {self.t('of')} {len(st['preguntas'])}",
                     11, True).pack(anchor="w", pady=(2, 6))
            # Barra de avance (porcentaje de preguntas ya respondidas)
            barra = tk.Frame(tarjeta, bg=p["PLACEHOLDER"], height=8)
            barra.pack(fill="x", pady=(0, 18))
            tk.Frame(barra, bg=p["C1"], height=8).place(
                relx=0, rely=0, relheight=1, relwidth=st["i"] / len(st["preguntas"]))
            etiqueta(q["q"], 17, True).pack(anchor="w", pady=(0, 16), fill="x")
            botones = []
            for k, texto in enumerate(q["options"]):
                b = self.boton(tarjeta, f"{'ABC'[k]}    {texto}", lambda k=k: responder(k), "suave",
                               tam=12, anchor="w", justify="left", wraplength=ancho_texto - 40)
                b.pack(fill="x", pady=5)
                botones.append(b)
            marco_resp = tk.Frame(tarjeta, bg=p["SURFACE"])
            marco_resp.pack(fill="x")

            # ---------- Respuesta: pinta correcta/incorrecta y explica por qué ----------
            def responder(k):
                if st["respondida"]:                # evita contar dos veces la misma pregunta
                    return
                st["respondida"] = True
                ok = k == q["answer"]
                if ok:
                    st["aciertos"] += 1
                for j, b in enumerate(botones):
                    if j == q["answer"]:
                        b.configure(state="disabled", bg=p["OK"], disabledforeground=p["ON_OK"])
                    elif j == k:
                        b.configure(state="disabled", bg=p["BAD"], disabledforeground=p["ON_BAD"])
                    else:
                        b.configure(state="disabled", disabledforeground=p["MUTED"])
                veredicto = self.t("correct") if ok else self.t("wrong")
                tk.Label(marco_resp, text=veredicto + q["why"], bg=p["SURFACE"], fg=p["TEXT"],
                         font=self.f(11, True), wraplength=ancho_texto, justify="left",
                         anchor="w").pack(anchor="w", fill="x", pady=(14, 10))
                ultima = st["i"] + 1 >= len(st["preguntas"])
                self.boton(marco_resp, self.t("see_score") if ultima else self.t("next_q"),
                           siguiente, "cta").pack(anchor="e")
                self.hablar(veredicto + q["why"])

            # El narrador lee la pregunta y sus opciones (solo si la voz está activada)
            self.hablar(self.t("voz_pregunta").format(n=st["i"] + 1) + f" {q['q']} " + " ".join(
                f"{'ABC'[k]}. {o}." for k, o in enumerate(q["options"])))

        def siguiente():
            st["i"] += 1
            mostrar_pregunta()

        # ---------- Resultado final: puntaje, mensaje y botones ----------
        def mostrar_resultado():
            n, total = st["aciertos"], len(st["preguntas"])
            # 5/5 perfecto · 3-4 muy bien · menos, "buen intento"
            mensaje = (self.t("score_5") if n == total else
                       self.t("score_good") if n >= total - 2 else self.t("score_low"))
            etiqueta(self.t("your_score").upper(), 10, True, p["MUTED"]).pack(anchor="center")
            tk.Label(tarjeta, text=f"{n} / {total}", bg=p["SURFACE"], fg=p["ACCENT"],
                     font=self.f(44, titulo=True)).pack(pady=(6, 6))
            tk.Label(tarjeta, text=mensaje, bg=p["SURFACE"], fg=p["TEXT"], font=self.f(13, True),
                     wraplength=ancho_texto, justify="center").pack(pady=(0, 14))

            # ---------- Pasaporte: sello del ave (ver Vistas/Pasaporte.py) ----------
            voz_sello = ""
            if n >= SELLO_MIN_ACIERTOS:
                nuevo = self.ganar_sello(ave["id"])
                self.mostrar_sello(tarjeta, ave, nuevo, perfecto=n == total)
                aviso = self.t("stamp_won") if nuevo else self.t("stamp_have")
                if nuevo:
                    ganados, de = self.progreso_pasaporte()
                    voz_sello = " " + self.t("voz_sello").format(n=ganados, total=de)
                color = p["CTA"]
            else:
                aviso = self.t("stamp_need").format(n=SELLO_MIN_ACIERTOS, total=total)
                color = p["MUTED"]
            tk.Label(tarjeta, text=aviso, bg=p["SURFACE"], fg=color, font=self.f(11, True),
                     wraplength=ancho_texto, justify="center").pack(pady=(0, 18))

            def repetir():                          # nueva ronda con otras preguntas
                st.update(i=0, aciertos=0, respondida=False,
                          preguntas=self._sorteo(ave["trivia"], st["vistas"]))
                mostrar_pregunta()

            self.boton(tarjeta, self.t("play_again"), repetir, "cta").pack(fill="x", pady=4)
            self.boton(tarjeta, self.t("back_to_bird"), lambda: self.ir("ave", ave),
                       "suave").pack(fill="x", pady=4)
            self.hablar(self.t("voz_puntaje").format(n=n, total=total) + " " + mensaje + voz_sello)

        mostrar_pregunta()
