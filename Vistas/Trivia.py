# =====================================================================
# Vistas/Trivia.py — trivia de 5 preguntas sobre un ave.
#
# Contiene: sorteo de preguntas, respuestas, puntaje final y el sello del pasaporte.
# Es una parte de la clase PanelAves (Interfaz.py): sus métodos usan `self`
# para acceder a la ventana, los colores (self.p), los textos (self.t) y el resto.
# =====================================================================
import random
import tkinter as tk

from PIL import ImageTk

import Estilo
from Config import SELLO_MIN_ACIERTOS
from Componentes import Efectos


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
        """Trivia (diseño Figma): título grande, tarjeta redondeada con la pregunta, barra de
        avance por segmentos y opciones tipo píldora. Al final, el puntaje y el sello."""
        p, ave = self.p, self.ave_actual
        # El progreso vive en self.trivia: así sobrevive si la pantalla se rearma
        # (por ejemplo al cambiar el tamaño de la ventana). `vistas` evita repetir preguntas.
        if self.trivia is None:
            vistas = set()
            self.trivia = {"i": 0, "aciertos": 0, "respondida": False, "vistas": vistas,
                           "preguntas": self._sorteo(ave["trivia"], vistas)}
        st = self.trivia
        cont = self._scroll()
        pagina = tk.Frame(cont.interior, bg=p["BG"], padx=28, pady=14)
        pagina.pack(fill="both", expand=True)
        arriba = tk.Frame(pagina, bg=p["BG"])
        arriba.pack(fill="x")
        self.pildora(arriba, self.t("back_to_bird"), lambda: self.ir("ave", ave), p["HOVER"], p["TITULO"],
                     p["BG"], tam=10, padx=14, pady=7).pack(side="left")
        tk.Label(pagina, text=f"{self.t('quiz_for')} · {ave['nombre'].upper()}", bg=p["BG"], fg=p["TITULO"],
                 font=self.f(22, titulo=True)).pack(pady=(4, 8))
        ancho = max(520, min(640, self.app.winfo_width() - 360))      # ancho de la tarjeta
        marco, tarjeta = self.tarjeta_redonda(pagina, radio=26, pad=(30, 24))
        marco.pack()

        def etiqueta(texto, tam, bold=False, color=None, **kw):
            return tk.Label(tarjeta, text=texto, bg=p["SURFACE"], fg=color or p["TITULO"],
                            font=self.f(tam, bold), wraplength=ancho, justify="center", **kw)

        # ---------- Una pregunta: número, barra por segmentos, enunciado y opciones ----------
        def mostrar_pregunta():
            for hijo in tarjeta.winfo_children():
                hijo.destroy()
            if st["i"] >= len(st["preguntas"]):
                return mostrar_resultado()
            q = st["preguntas"][st["i"]]
            st["respondida"] = False
            total = len(st["preguntas"])
            etiqueta(f"{self.t('question_of')} {st['i'] + 1} {self.t('of')} {total}", 12, True).pack()
            # Barra de avance: verde = respondidas, naranja = la actual, gris = las que faltan
            barra = tk.Canvas(tarjeta, width=ancho, height=12, bg=p["SURFACE"], highlightthickness=0)
            barra.pack(pady=(10, 16))
            seg = (ancho - (total - 1) * 8) // total
            barra._fotos = []
            for k in range(total):
                color = p["OK"] if k < st["i"] else (p["CTA"] if k == st["i"] else p["PLACEHOLDER"])
                f = ImageTk.PhotoImage(Efectos.barra(seg, 10, color))
                barra._fotos.append(f)
                barra.create_image(k * (seg + 8), 1, anchor="nw", image=f)
            etiqueta(q["q"], 19, True).pack(pady=(0, 16))
            opciones = [self._opcion_trivia(tarjeta, "ABC"[k], texto, ancho, lambda k=k: responder(k))
                        for k, texto in enumerate(q["options"])]
            for o in opciones:
                o.pack(pady=5)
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
                for j, o in enumerate(opciones):
                    o.estado("bien" if j == q["answer"] else ("mal" if j == k else "apagada"))
                veredicto = self.t("correct") if ok else self.t("wrong")
                tinte = Estilo.mezclar(p["SURFACE"], p["OK"] if ok else p["BAD"], 0.18)
                caja, dentro = self.tarjeta_redonda(marco_resp, color=tinte, radio=16, pad=(14, 10),
                                                    fondo=p["SURFACE"])
                caja.pack(pady=(10, 8))
                tk.Label(dentro, text=("🍃 " if ok else "✘ ") + veredicto.strip("✔✘ ") + " " + q["why"],
                         bg=tinte, fg=p["TEXT"], font=self.f(11, True), wraplength=ancho - 40,
                         justify="left").pack()
                ultima = st["i"] + 1 >= len(st["preguntas"])
                self.pildora(marco_resp, self.t("see_score") if ultima else self.t("next_q"), siguiente,
                             p["CTA"], "#FFFFFF", p["SURFACE"], tam=12, padx=24, pady=11,
                             degradado=("#FF9A3D", "#FF6A1A")).pack(anchor="e")
                self.hablar(veredicto + q["why"])

            # El narrador lee la pregunta y sus opciones (solo si la voz está activada)
            self.hablar(self.t("voz_pregunta").format(n=st["i"] + 1) + f" {q['q']} " + " ".join(
                f"{'ABC'[k]}. {o}." for k, o in enumerate(q["options"])))

        def siguiente():
            st["i"] += 1
            mostrar_pregunta()

        # ---------- Resultado final: puntaje, mensaje, sello y botones ----------
        def mostrar_resultado():
            n, total = st["aciertos"], len(st["preguntas"])
            # 5/5 perfecto · 3-4 muy bien · menos, "buen intento"
            mensaje = (self.t("score_5") if n == total else
                       self.t("score_good") if n >= total - 2 else self.t("score_low"))
            etiqueta(self.t("your_score").upper(), 10, True, p["MUTED"]).pack()
            tk.Label(tarjeta, text=f"{n} / {total}", bg=p["SURFACE"], fg=p["OK"] if n >= SELLO_MIN_ACIERTOS
                     else p["ACCENT"], font=self.f(48, titulo=True)).pack(pady=(2, 2))
            etiqueta(mensaje, 14, True).pack(pady=(0, 10))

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
            etiqueta(aviso, 11, True, color).pack(pady=(0, 16))

            def repetir():                          # nueva ronda con otras preguntas
                st.update(i=0, aciertos=0, respondida=False,
                          preguntas=self._sorteo(ave["trivia"], st["vistas"]))
                mostrar_pregunta()

            self.pildora(tarjeta, self.t("play_again"), repetir, p["CTA"], "#FFFFFF", p["SURFACE"], tam=13,
                         padx=60, pady=12, degradado=("#FF9A3D", "#FF6A1A")).pack(pady=4)
            self.pildora(tarjeta, self.t("back_to_bird"), lambda: self.ir("ave", ave), p["HOVER"], p["TITULO"],
                         p["SURFACE"], tam=11, padx=40, pady=9).pack(pady=4)
            self.hablar(self.t("voz_puntaje").format(n=n, total=total) + " " + mensaje + voz_sello)

        mostrar_pregunta()

    def _opcion_trivia(self, parent, letra, texto, ancho, comando):
        """Opción de respuesta: píldora con un círculo con la letra. estado(): "bien"
        (verde con ✓), "mal" (roja con ✘) o "apagada" (después de responder)."""
        p = self.p
        fuente = self.f(13, True)
        lineas = self._lineas(texto, self._fuente(fuente), ancho - 110, 2)
        alto = 52 if len(lineas) == 1 else 72
        c = tk.Canvas(parent, width=ancho, height=alto, bg=p["SURFACE"], highlightthickness=0, bd=0,
                      cursor="hand2")
        estado = {"activa": True}

        def dibujar(fondo_col, texto_col, circ_col, circ_txt, marca=""):
            c.delete("all")
            pil = ImageTk.PhotoImage(Efectos.pildora(ancho, alto, fondo_col))
            circ = ImageTk.PhotoImage(Efectos.circulo(36, circ_col))
            c._fotos = (pil, circ)
            c.create_image(0, 0, anchor="nw", image=pil)
            c.create_image(32, alto / 2, image=circ)
            c.create_text(32, alto / 2, text=letra, fill=circ_txt, font=self.f(12, True))
            c.create_text(62, alto / 2, anchor="w", text="\n".join(lineas), font=fuente, fill=texto_col)
            if marca:
                c.create_text(ancho - 26, alto / 2, text=marca, fill=texto_col, font=self.f(16, True))

        normal = lambda: dibujar(p["HOVER"], p["TITULO"], p["ACCENT"], "#FFFFFF")
        normal()

        def entrar(_):
            if estado["activa"]:
                dibujar(Estilo.hover_de(p["HOVER"]), p["TITULO"], p["ACCENT"], "#FFFFFF")

        def salir(_):
            if estado["activa"]:
                normal()

        def cambiar(tipo):
            estado["activa"] = False
            c.configure(cursor="")
            if tipo == "bien":
                dibujar(p["OK"], p["ON_OK"], Estilo.mezclar(p["OK"], "#FFFFFF", 0.3), p["ON_OK"], "✓")
            elif tipo == "mal":
                dibujar(p["BAD"], p["ON_BAD"], Estilo.mezclar(p["BAD"], "#FFFFFF", 0.3), p["ON_BAD"], "✘")
            else:
                dibujar(p["HOVER"], p["MUTED"], p["PLACEHOLDER"], p["MUTED"])

        c.bind("<Enter>", entrar)
        c.bind("<Leave>", salir)
        c.bind("<Button-1>", lambda e: estado["activa"] and comando())
        c.estado = cambiar
        c._voz = f"{letra}. {texto}"
        return c
