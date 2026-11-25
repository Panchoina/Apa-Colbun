# =====================================================================
# Idiomas/es.py — textos de la interfaz en español.
#
# Cada clave debe existir también en el otro idioma (Idiomas/__init__.py lo revisa
# al iniciar). Los textos con {n}, {s} o {total} se completan con .format().
# =====================================================================

ES = {

    # ---------- General ----------
    "app_title": "Aves del Parque Angostura",
    "lang_btn": "EN",

    # ---------- Encabezado y navegación ----------
    "nav_home": "Inicio",
    "nav_today": "Aves de hoy",
    "nav_live": "Cámara en vivo",
    "nav_settings": "Configuración",
    "voice_on": "🔊 Voz: Sí",
    "voice_off": "🔇 Voz: No",
    "back": "←  Volver",
    "back_birds": "←  Todas las aves",

    # ---------- Inicio ----------
    "hero_title": "CONOCE LAS AVES DE ANGOSTURA",
    "hero_sub": "Toca un ave para escuchar su canto, descubrir sus secretos y responder una trivia rápida.",
    "seen_today": "● Vista hoy",
    "species_today": "especies avistadas hoy",

    # ---------- Ficha del ave ----------
    "photos_today": "📸  Fotos de hoy",
    "photo_one": "📸  Foto",
    "photo_ref": "Foto de referencia",
    "spotted_at": "Avistada hoy a las",
    "no_photos": "Aún no hay fotos de esta ave hoy. Aparecerán aquí automáticamente apenas la cámara la vea.",
    "habitat": "Hábitat",
    "diet": "Alimentación",
    "local_name": "También llamada",
    "did_you_know": "💡  ¿SABÍAS QUE…?",
    "read_aloud": "🔊  Léemelo en voz alta",
    "pause_read": "⏸  Pausar",
    "resume_read": "▶  Continuar",
    "quiz_btn": "🧠  Pon a prueba tus conocimientos · 5 preguntas",

    # ---------- Reproductor de sonido ----------
    "rp_hear": "Escucha su canto",
    "rp_nosound": "Aún no hay sonido para esta ave.",
    "rp_noload": "No se pudo cargar el sonido.",
    "rp_play": "▶ Reproducir",
    "rp_stop": "■ Detener",
    "rp_pause": "⏸ Pausa",
    "rp_resume": "▶ Continuar",
    "rp_volume": "Volumen",

    # ---------- Trivia ----------
    "quiz_for": "TRIVIA",
    "question_of": "Pregunta",
    "of": "de",
    "next_q": "Siguiente pregunta  →",
    "see_score": "Ver mi puntaje  →",
    "correct": "✔  ¡Correcto! ",
    "wrong": "✘  No es esa. ",
    "your_score": "Tu puntaje",
    "play_again": "Intentar de nuevo",
    "back_to_bird": "Volver al ave",
    "score_5": "¡Perfecto! Eres un verdadero experto en aves. 🏆",
    "score_good": "¡Muy bien! Conoces bien a las aves. 🌟",
    "score_low": "¡Buen intento! Lee sobre esta ave y vuelve a intentarlo. 🐦",

    # ---------- Pasaporte de aves ----------
    "passport_title": "Tu pasaporte del humedal",
    "passport_hint": "Acierta {n} de 5 preguntas en la trivia de cada ave para ganar su sello.",
    "passport_done": "¡Completaste el pasaporte! Eres un experto del humedal. 🏆",
    "new_visitor": "↺  Nuevo visitante",
    "stamp_title": "SELLO",
    "stamp_won": "¡Ganaste un sello para tu pasaporte!",
    "stamp_have": "Ya tienes el sello de esta ave en tu pasaporte.",
    "stamp_need": "Acierta {n} de {total} para ganar el sello de esta ave.",
    "voz_sello": "Ganaste un sello. Llevas {n} de {total}.",

    # ---------- Aves de hoy ----------
    "today_title": "HOY EN EL HUMEDAL",
    "today_sub": "Estas son las aves que nuestra cámara ha visto hoy.",
    "sightings": "avistamientos",
    "different_species": "especies distintas",
    "busiest": "Hora con más actividad",
    "most_seen": "La más vista",
    "last_seen": "Vista por última vez a las",
    "seen_once": "Vista 1 vez hoy",
    "seen_times": "Vista {n} veces hoy",
    "empty_title": "Aún no hay aves avistadas hoy",
    "empty_text": "Abre la cámara en vivo: ¡pueden aparecer en cualquier momento!",
    "open_live": "📹  Abrir la cámara en vivo",

    # ---------- Cámara en vivo ----------
    "live_on": "●  EN VIVO desde el humedal",
    "live_rec": "▶  Mostrando video grabado",
    "live_rec_cam": "Video grabado · cámara sin conexión",
    "live_rec_local": "Video grabado · servidor sin conexión",
    "live_no_server": "Servidor sin conexión",
    "live_connecting": "Conectando con la cámara…",
    "live_error": "El video no está disponible por ahora.",
    "no_cv": "La vista de cámara necesita OpenCV instalado.",
    "new_sighting": "NUEVO AVISTAMIENTO",

    # ---------- Configuración ----------
    "settings_title": "Configuración",
    "accessibility": "Accesibilidad",
    "appearance": "Apariencia",
    "language": "Idioma",
    "admin_panel": "Zona del personal",
    "text_size": "Tamaño del texto",
    "normal": "Normal",
    "large": "Grande",
    "xlarge": "Muy grande",
    "contrast": "Alto contraste",
    "contrast_d": "Colores fuertes, más fáciles de ver.",
    "narration": "Narrador de voz",
    "narration_d": "Lee en voz alta las pantallas, los botones, las preguntas y los nuevos avistamientos.",
    "test_voice": "🔊  Probar la voz",
    "test_voice_text": "¡Hola! Soy tu guía de aves.",
    "subtitles": "Subtítulos de sonido",
    "subtitles_d": "Muestra un subtítulo en pantalla cuando suena un ave.",
    "caption_text": "♪  Sonando el canto de",
    "theme": "Tema",
    "light": "Claro",
    "dark": "Oscuro",
    "theme_note": "El alto contraste está activado, por eso el tema no tiene efecto.",
    "reset": "Restablecer valores",
    "no_tts": "La voz no está instalada. Ejecuta: pip install kokoro sounddevice",
    "voice_hello": "Voz activada.",
    "on": "SÍ",
    "off": "NO",
    "lang_note": "Idioma",
    "lang_d": "Elige el idioma de las pantallas y de la voz.",

    # ---------- Narrador (lo que dice la voz) ----------
    "intro_home": "Inicio. Toca un ave para conocerla.",
    "intro_live": "Cámara en vivo. Los nuevos avistamientos aparecerán aquí.",
    "intro_settings": "Configuración.",
    "voz_dato": "¿Sabías que?",
    "voz_pregunta": "Pregunta {n}.",
    "voz_puntaje": "Obtuviste {n} de {total}.",
    "voz_nuevo": "Nuevo avistamiento.",
    "voz_hoy": "Aves de hoy. {s} avistamientos de {n} especies distintas.",
    "voice_pressed": "",

    # ---------- Fechas ----------
    "dias": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
    "meses": [
        "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
        "noviembre", "diciembre",
    ],

    # ---------- Administrador: acceso ----------
    "admin_title": "Acceso del personal",
    "user": "Usuario",
    "password": "Contraseña",
    "login": "Ingresar",
    "login_error": "Usuario o contraseña incorrectos",

    # ---------- Administrador: lista de aves y detección ----------
    "admin_birds": "Aves registradas",
    "detection": "⚙  Configuración de detección",
    "exit_admin": "Salir",
    "detection_help": "Solo el personal debe cambiar estos valores.",
    "conf": "Umbral de confianza",
    "cam_url": "URL de la cámara",
    "reg_interval": "Pausa entre avistamientos (segundos)",
    "apply": "Aplicar",
    "applied": "Configuración aplicada",
    "detection_remote": (
        "La detección la hace el PC servidor (Detector.py). El umbral de confianza, los votos "
        "necesarios y la cámara se cambian en servidor/Config.py, en el PC servidor."
    ),
    "server_conn": "Conexión con el servidor",
    "server_and_det": "Servidor y detección",
    "det_title": "Detección (PC servidor)",
    "det_help": "Estos valores los usa Detector.py en el PC servidor. Al guardar se envían directo al servidor y se aplican al instante, sin reiniciar nada.",
    "det_cam_ip": "IP de la cámara",
    "det_cam_full": "Dirección completa:",
    "det_cam_help": "Escribe la IP de la cámara (o pega la dirección completa).",
    "det_votes": "Votos necesarios para confirmar un ave",
    "det_votes_help": "Durante la votación se cuenta cuántas veces el modelo ve cada especie; se confirma la que más aparece, solo si llega a este número.",
    "det_loading": "Cargando la configuración del servidor…",
    "det_current": "Estos son los valores que está usando el servidor.",
    "det_no_server": "No hay conexión con el servidor: revisa que Detector.py esté abierto y la IP del servidor.",
    "det_save": "Guardar y aplicar",
    "det_saving": "Enviando al servidor…",
    "det_applied": "El servidor aplicó los cambios.",
    "det_error": "No se pudo enviar la configuración al servidor.",
    "server_ip": "IP del PC servidor",
    "server_ip_help": "De esta IP se toman la base de datos y el video en vivo. Ejemplo: 192.168.1.84",
    "server_test": "Probar conexión",
    "server_save": "Guardar",
    "server_testing": "Probando la conexión…",
    "server_db_ok": "Base de datos: conectada",
    "server_db_fail": "Base de datos: sin conexión",
    "server_video_ok": "Video en vivo: disponible",
    "server_video_fail": "Video en vivo: sin conexión (¿está abierto Detector.py?)",
    "server_saved": "IP guardada: la app ya usa el nuevo servidor",
    "server_invalid": "Escribe una IP válida, por ejemplo 192.168.1.84",

    # ---------- Administrador: edición de un ave ----------
    "editing": "Editando",
    "name": "Nombre",
    "description": "Descripción",
    "status": "Estado",
    "conservation": "Estado de conservación",
    "image": "Imagen",
    "audio": "Audio",
    "edit": "Editar",
    "save": "Guardar cambios",
    "saving": "Guardando…",
    "saved": "Cambios guardados",
    "save_error": "No se pudo guardar en la base de datos",
    "active": "Activa",
    "inactive": "Inactiva",
    "choose": "Examinar…",
    "lang_es": "Español",
    "lang_en": "Inglés",
    "fun_fact": "Dato curioso",
    "required_name": "El nombre en español es obligatorio",
    "copy_error": "No se pudo copiar el archivo",
    "discard_edit": "¿Descartar los cambios sin guardar?",

    # ---------- Administrador: traducción automática ----------
    "translate": "Traducir al inglés  ▸",
    "translating": "Traduciendo…",
    "auto_note": "⚠ Traducción automática: revísala antes de guardar.",
    "no_translator": "Traductor no instalado",
    "nothing_translate": "No hay nada que traducir: primero cambia el texto en español.",

    # ---------- Administrador: restablecer predeterminado ----------
    "restore": "↺  Restablecer predeterminado",
    "restore_confirm": (
        "Se borrarán los cambios del personal para {n} (en español e inglés) y volverán los textos, "
        "la imagen y el sonido originales. El ave también quedará activa.\n\n¿Continuar?"
    ),
    "restored": "Textos originales restablecidos",
    "restore_error": "No se pudo restablecer",
    "nothing_restore": "Esta ave no tiene cambios que deshacer.",
}
