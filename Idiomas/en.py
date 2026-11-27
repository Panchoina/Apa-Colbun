# =====================================================================
# Idiomas/en.py — textos de la interfaz en inglés.
#
# Cada clave debe existir también en el otro idioma (Idiomas/__init__.py lo revisa
# al iniciar). Los textos con {n}, {s} o {total} se completan con .format().
# =====================================================================

EN = {

    # ---------- General ----------
    "app_title": "Angostura Park Birds",
    "lang_btn": "ES",

    # ---------- Encabezado y navegación ----------
    "nav_home": "Home",
    "nav_today": "Today's birds",
    "nav_live": "Live camera",
    "nav_settings": "Settings",
    "voice_on": "🔊 Voice: On",
    "voice_off": "🔇 Voice: Off",
    "back": "←  Back",
    "back_birds": "←  All birds",

    # ---------- Inicio ----------
    "hero_title": "MEET THE BIRDS OF ANGOSTURA",
    "hero_title_2": "Meet the birds of Angostura",
    "hero_sub": "Tap a bird to hear its song, discover its secrets and take a quick quiz.",
    "seen_today": "● Seen today",
    "species_today": "species spotted today",

    # ---------- Ficha del ave ----------
    "photos_today": "📸  Photos from today",
    "photo_one": "📸  Photo",
    "photo_ref": "Reference photo",
    "spotted_at": "Spotted today at",
    "no_photos": (
        "No photos of this bird yet today. They appear here automatically as soon as the camera "
        "spots it."
    ),
    "habitat": "Habitat",
    "diet": "Diet",
    "local_name": "Known in Chile as",
    "did_you_know": "💡  DID YOU KNOW?",
    "read_aloud": "🔊  Read this to me",
    "pause_read": "⏸  Pause",
    "resume_read": "▶  Resume",
    "quiz_btn": "🧠  Test your knowledge · 5 questions",

    # ---------- Reproductor de sonido ----------
    "rp_hear": "Hear its call",
    "rp_nosound": "No sound available for this bird yet.",
    "rp_noload": "The sound could not be loaded.",
    "rp_play": "▶ Play",
    "rp_stop": "■ Stop",
    "rp_pause": "⏸ Pause",
    "rp_resume": "▶ Resume",
    "rp_volume": "Volume",

    # ---------- Trivia ----------
    "quiz_for": "QUIZ",
    "question_of": "Question",
    "of": "of",
    "next_q": "Next question  →",
    "see_score": "See my score  →",
    "correct": "✔  Correct! ",
    "wrong": "✘  Not quite. ",
    "your_score": "Your score",
    "play_again": "Try again",
    "back_to_bird": "Back to the bird",
    "score_5": "Perfect! You are a true bird expert. 🏆",
    "score_good": "Great job! You know your birds. 🌟",
    "score_low": "Nice try! Read about this bird and give it another go. 🐦",

    # ---------- Pasaporte de aves ----------
    "passport_title": "Your wetland passport",
    "passport_hint": "Get {n} out of 5 right in each bird's quiz to earn its stamp.",
    "passport_done": "Passport complete! You are a wetland expert. 🏆",
    "passport_card": "Wetland passport",
    "passport_sub": "stamps",
    "passport_go": "Complete your journey",
    "new_visitor": "↺  New visitor",
    "stamp_title": "STAMP",
    "stamp_won": "You earned a stamp for your passport!",
    "stamp_have": "You already have this bird's stamp in your passport.",
    "stamp_need": "Get {n} out of {total} right to earn this bird's stamp.",
    "voz_sello": "You earned a stamp. You have {n} of {total}.",

    # ---------- Aves de hoy ----------
    "today_title": "TODAY AT THE WETLAND",
    "today_sub": "Here are the birds our camera has spotted today.",
    "sightings": "sightings",
    "different_species": "different species",
    "busiest": "Busiest hour",
    "most_seen": "Most seen",
    "last_seen": "Last seen at",
    "seen_once": "Seen once today",
    "seen_times": "Seen {n} times today",
    "empty_title": "No birds spotted yet today",
    "empty_text": "Open the live camera: they could show up any minute!",
    "open_live": "📹  Open the live camera",

    # ---------- Cámara en vivo ----------
    "live_on": "●  LIVE from the wetland",
    "live_rec": "▶  Showing recorded footage",
    "live_rec_cam": "Recorded video · camera offline",
    "live_rec_local": "Recorded video · server offline",
    "live_no_server": "Server offline",
    "live_connecting": "Connecting to the camera…",
    "live_error": "The video is not available right now.",
    "no_cv": "The camera view needs OpenCV installed.",
    "new_sighting": "NEW SIGHTING",

    # ---------- Configuración ----------
    "settings_title": "Settings",
    "settings_sub": "Adjust the app so it is comfortable for you",
    "text_size_d": "Make the letters bigger to read more easily.",
    "theme_d": "Light for the day, dark to rest your eyes.",
    "accessibility": "Accessibility",
    "appearance": "Appearance",
    "language": "Language",
    "admin_panel": "Staff area",
    "text_size": "Text size",
    "normal": "Normal",
    "large": "Large",
    "xlarge": "Extra large",
    "contrast": "High contrast",
    "contrast_d": "Strong colors that are easier to see.",
    "narration": "Voice narrator",
    "narration_d": "Reads screens, questions and new sightings aloud.",
    "test_voice": "🔊  Test the voice",
    "test_voice_text": "Hello! I am your bird guide.",
    "subtitles": "Sound captions",
    "subtitles_d": "Shows a caption on screen whenever a bird sound plays.",
    "caption_text": "♪  Playing the call of the",
    "theme": "Theme",
    "light": "Light",
    "dark": "Dark",
    "theme_note": "High contrast mode is on, so the theme choice has no effect.",
    "reset": "Reset to defaults",
    "no_tts": "Voice is not installed. Run: pip install kokoro sounddevice",
    "voice_hello": "Voice on.",
    "on": "ON",
    "off": "OFF",
    "lang_note": "Language",
    "lang_d": "Choose the language of the screens and the voice.",

    # ---------- Narrador (lo que dice la voz) ----------
    "intro_home": "Home. Tap a bird to learn about it.",
    "intro_live": "Live camera. New sightings will pop up here.",
    "intro_settings": "Settings.",
    "voz_dato": "Did you know?",
    "voz_pregunta": "Question {n}.",
    "voz_puntaje": "You scored {n} out of {total}.",
    "voz_nuevo": "New sighting.",
    "voz_hoy": "Today's birds. {s} sightings of {n} different species.",
    "voice_pressed": "",

    # ---------- Fechas ----------
    "dias": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "meses": [
        "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
        "November", "December",
    ],

    # ---------- Administrador: marco del panel ----------
    "admin_header": "Staff panel",
    "admin_header_sub": "Angostura Park · Colbún",
    "admin_badge": "ADMIN MODE",
    "admin_notice": "🔒  Authorized staff only · Visitors cannot see this section",
    "admin_back_app": "⎋  Back to the app",
    "admin_menu_birds": "🐦  Registered birds",
    "admin_menu_detection": "⚙  Server and detection",
    "admin_session": "Signed in as",
    "admin_birds_sub": "{n} species · Tap \"Edit\" to change texts, photo, sound or status",
    "col_bird": "BIRD",
    "col_status": "STATUS",
    "col_texts": "TEXTS",
    "texts_edited": "Edited",
    "texts_original": "Original",
    "edit_btn": "Edit  ›",
    "admin_login_note": "Sign in with your Angostura Park staff account.",
    "admin_edit_title": "Edit bird",
    "detection_title": "Detection settings",

    # ---------- Administrador: acceso ----------
    "admin_title": "Staff access",
    "user": "Username",
    "password": "Password",
    "login": "Log in",
    "login_error": "Incorrect username or password",

    # ---------- Administrador: lista de aves y detección ----------
    "admin_birds": "Registered birds",
    "detection": "⚙  Detection settings",
    "exit_admin": "Exit",
    "detection_help": "Only staff should change these values.",
    "conf": "Confidence threshold",
    "cam_url": "Camera URL",
    "reg_interval": "Pause between sightings (seconds)",
    "apply": "Apply",
    "applied": "Settings applied",
    "detection_remote": (
        "Detection runs on the server PC (Detector.py). Confidence threshold, required votes "
        "and camera are set in servidor/Config.py on the server PC."
    ),
    "server_conn": "Server connection",
    "server_and_det": "Server and detection",
    "det_title": "Detection (server PC)",
    "det_help": "These values are used by Detector.py on the server PC. When saved, they are sent straight to the server and applied instantly, without restarting anything.",
    "det_cam_ip": "Camera IP address",
    "det_cam_full": "Full address:",
    "det_cam_help": "Type the camera IP (or paste the full address).",
    "det_votes": "Votes needed to confirm a bird",
    "det_votes_help": "During the vote, the model's sightings of each species are counted; the most frequent one is confirmed only if it reaches this number.",
    "det_loading": "Loading the server settings…",
    "det_current": "These are the values the server is using.",
    "det_no_server": "No connection to the server: check that Detector.py is running and the server IP.",
    "det_save": "Save and apply",
    "det_saving": "Sending to the server…",
    "det_applied": "The server applied the changes.",
    "det_error": "Could not send the settings to the server.",
    "server_ip": "Server PC IP address",
    "server_ip_help": "The database and the live video come from this IP. Example: 192.168.1.84",
    "server_test": "Test connection",
    "server_save": "Save",
    "server_testing": "Testing the connection…",
    "server_db_ok": "Database: connected",
    "server_db_fail": "Database: not connected",
    "server_video_ok": "Live video: available",
    "server_video_fail": "Live video: not connected (is Detector.py running?)",
    "server_saved": "IP saved: the app is now using the new server",
    "server_invalid": "Enter a valid IP, for example 192.168.1.84",

    # ---------- Administrador: edición de un ave ----------
    "editing": "Editing",
    "name": "Name",
    "description": "Description",
    "status": "Status",
    "conservation": "Conservation status",
    "image": "Image",
    "audio": "Audio",
    "edit": "Edit",
    "save": "Save changes",
    "saving": "Saving…",
    "saved": "Changes saved",
    "save_error": "Could not save to the database",
    "active": "Active",
    "inactive": "Inactive",
    "choose": "Browse…",
    "lang_es": "Spanish",
    "lang_en": "English",
    "fun_fact": "Fun fact",
    "required_name": "The Spanish name is required",
    "copy_error": "Could not copy the file",
    "discard_edit": "Discard unsaved changes?",

    # ---------- Administrador: traducción automática ----------
    "translate": "Translate to English  ▸",
    "translating": "Translating…",
    "auto_note": "⚠ Automatic translation: please review it before saving.",
    "no_translator": "Translator not installed",
    "nothing_translate": "Nothing to translate: change the Spanish text first.",

    # ---------- Administrador: restablecer predeterminado ----------
    "restore": "↺  Restore defaults",
    "restore_confirm": (
        "This deletes the staff edits for {n} (Spanish and English) and restores the original "
        "texts, image and sound. The bird will also be set as active.\n\nContinue?"
    ),
    "restored": "Original texts restored",
    "restore_error": "Could not restore",
    "nothing_restore": "This bird has no changes to undo.",
}
