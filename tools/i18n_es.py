"""The Spanish for the member pages. Edit here, then run:

    python tools/i18n_es.py        (writes window.SB_I18N in theme/assets/sb-i18n.js, then checks nothing is missing)

Keys are the English exactly as the templates and the Python have them (spaces collapsed). Placeholders in braces
({n}, {t}, {title} ...) stay as they are. Tone: warm, "tú", neutral Latin-American Spanish (carro, manejar).
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

ES = {
    # waitlist
    "Spoken Miles opens for sale very soon": "Spoken Miles sale a la venta muy pronto",
    "Lesson 1 is already yours. Leave your email and we'll write once, the day the full course is ready, with an early-listener price.":
        "La lección 1 ya es tuya. Déjanos tu correo y te escribiremos una sola vez, el día que el curso completo esté listo, con un precio para los primeros.",
    "Your email": "Tu correo",
    "We only use it for this one message. You can ask us to remove it any time.":
        "Solo lo usamos para ese mensaje. Puedes pedirnos que lo borremos cuando quieras.",
    "You're on the list": "Ya estás en la lista",
    "We'll write once, the day it opens. Until then, lesson 1 is waiting in your library.":
        "Te escribiremos una vez, el día que abra. Mientras tanto, la lección 1 te espera en tu biblioteca.",
    "Offline and downloads": "Sin conexión y descargas", "Save every lesson I own": "Guardar todas mis lecciones", "Stop saving": "Dejar de guardar", "Install Spoken Miles": "Instalar Spoken Miles",
    "Not now": "Ahora no", "Tell me when it opens": "Avísame cuando abra", "Great": "Perfecto",
    # tiles, levels, phrases
    "Done": "Hecha", "{pct}% heard": "{pct}% escuchada", "Locked": "Bloqueada", "Free": "Gratis", "Ready": "Lista",
    "Level {n}": "Nivel {n}", "Lesson {n}": "Lección {n}",
    "a woman says": "lo dice una mujer", "a man says": "lo dice un hombre", "tap to show the answer": "toca para ver la respuesta",
    # offers
    "one time, yours to keep": "pago único, tuyo para siempre", "Best value": "La mejor opción", "You picked this one": "Elegiste esta",
    "Level 1 · First Steps": "Nivel 1 · Primeros pasos", "Complete course · Levels 1 to 5": "Curso completo · Niveles 1 a 5",
    "Upgrade · Levels 2 to 5": "Ampliación · Niveles 2 a 5", "Get Level 1": "Quiero el nivel 1",
    "Get the complete course": "Quiero el curso completo", "Get Levels 2 to 5": "Quiero los niveles 2 a 5",
    "30 lessons × 45 minutes (22½ hours)": "30 lecciones de 45 minutos (22,5 horas)",
    "600 phrases in 30 real situations": "600 frases en 30 situaciones reales",
    "Phrase sheet and full transcript for each lesson": "Hoja de frases y transcripción de cada lección",
    "Play in the app or download the MP3s": "Escúchalas en la app o descarga los MP3",
    "All 150 lessons × 45 minutes (112 hours)": "Las 150 lecciones de 45 minutos (112 horas)",
    "3,000 phrases across five levels": "3.000 frases en cinco niveles",
    "Regional accents and slang in Level 5": "Acentos y expresiones de cada región en el nivel 5",
    "Less than buying the levels one by one": "Menos que comprar los niveles uno por uno",
    "Levels 2 to 5: 120 more lessons (90 hours)": "Niveles 2 a 5: 120 lecciones más (90 horas)",
    "2,400 more phrases, up to fluent and local": "2.400 frases más, hasta hablar con soltura",
    "Your Level 1 progress carries straight on": "Sigues justo donde vas en el nivel 1",
    "In your library": "En tu biblioteca",
    "Paid": "Pagado", "A gift": "Un regalo", "Refunded": "Reembolsado",
    "Level 1": "Nivel 1", "Levels 1 to 5": "Niveles 1 a 5", "Levels 2 to 5": "Niveles 2 a 5",
    # frame
    "Signed out. See you soon!": "Sesión cerrada. ¡Hasta pronto!", "Sign in": "Entrar", "Listen free": "Escucha gratis",
    "Your library": "Tu biblioteca", "Your account": "Tu cuenta", "Appearance": "Apariencia", "Auto": "Automático",
    "Light": "Claro", "Dark": "Oscuro", "Submit feedback": "Enviar comentarios", "Privacy &amp; Terms": "Privacidad y condiciones",
    "Sign out": "Cerrar sesión", "Speak a new language in the minutes you already have.": "Habla un idioma nuevo en los minutos que ya tienes.",
    "Prices": "Precios", "You": "Tú", "Main": "Principal", "Library": "Biblioteca", "Courses": "Cursos",
    "That page is for admins only.": "Esa página es solo para administradores.",
    # sign in
    "Continue with Google": "Continuar con Google", "At least 8 characters": "Al menos 8 caracteres", "Show": "Ver", "Hide": "Ocultar",
    "Welcome to Spoken Miles!": "¡Bienvenido a Spoken Miles!", "Welcome back!": "¡Qué bueno verte de nuevo!", "Welcome back": "Hola de nuevo",
    "Sign in to pick up where you stopped.": "Entra para seguir donde te quedaste.",
    "Create your free account": "Crea tu cuenta gratis",
    "Lesson 1 is yours, all 45 minutes. It takes a few seconds.": "La lección 1 es tuya, los 45 minutos. Tarda unos segundos.",
    "Create account": "Crear cuenta", "Reset your password": "Cambia tu contraseña",
    "We'll email you a link to choose a new password.": "Te enviaremos un enlace para elegir una contraseña nueva.",
    "Send the link": "Enviar el enlace", "Your name": "Tu nombre", "Email": "Correo", "Password": "Contraseña", "or": "o",
    "Forgot your password?": "¿Olvidaste tu contraseña?", "Back to sign in": "Volver a entrar", "About Spoken Miles": "Qué es Spoken Miles",
    "Sign in or create an account": "Entra o crea una cuenta",
    "Make your free account first. It takes a few seconds.": "Primero crea tu cuenta gratis. Tarda unos segundos.",
    # buy
    "Pay once. Keep every lesson. Listen anywhere.": "Pagas una vez. Te quedas con todas las lecciones. Escúchalas donde sea.",
    "Sales open very soon. The buttons put you on the list for opening day, with an early-listener price.":
        "La venta abre muy pronto. Los botones te apuntan en la lista para el día de apertura, con un precio para los primeros.",
    "Learn Spanish": "Aprender español", "Learn English": "Aprender inglés", "Course": "Curso", "days": "días",
    "Speak or it's free.": "Hablas o es gratis.",
    "Do the first five lessons, out loud. If you can't greet someone, order a coffee and ask for directions, write to us within the guarantee period for a full refund. No forms, no questions.":
        "Haz las primeras cinco lecciones, en voz alta. Si no puedes saludar, pedir un café y preguntar una dirección, escríbenos dentro del plazo de la garantía y te devolvemos todo. Sin formularios, sin preguntas.",
    "Secure checkout by Stripe. We never see your card.": "Pago seguro con Stripe. Nunca vemos tu tarjeta.",
    "One payment. No subscription, nothing to cancel.": "Un solo pago. Sin suscripción, nada que cancelar.",
    "Lessons unlock the moment you pay, in the app and as MP3s.": "Las lecciones se abren en cuanto pagas, en la app y como MP3.",
    "Not sure yet? Make a free account and the whole of lesson 1 is yours.": "¿Aún no te decides? Crea una cuenta gratis y la lección 1 completa es tuya.",
    "Listen to lesson 1 free": "Escucha la lección 1 gratis", "See the courses": "Ver los cursos", "Open your library": "Abre tu biblioteca",
    # lesson
    "Unlock Level 1 to hear this lesson": "Desbloquea el nivel 1 para escuchar esta lección",
    "This lesson is in Levels 2 to 5": "Esta lección está en los niveles 2 a 5",
    "Here's a taste: the first 3 of its 20 new phrases. Pay once and every lesson in the level is yours to keep.":
        "Aquí tienes una muestra: las 3 primeras de sus 20 frases nuevas. Pagas una vez y todas las lecciones del nivel son tuyas.",
    "Picking up where you stopped, at {t}.": "Sigues donde te quedaste, en {t}.",
    "A taste: 3 of this lesson's 20 new phrases.": "Una muestra: 3 de las 20 frases nuevas de esta lección.",
    "Read them after the lesson, not while driving. Quiz yourself hides the answers: say them out loud, then tap to check.":
        "Léelas después de la lección, no mientras manejas. «Ponte a prueba» oculta las respuestas: dilas en voz alta y toca para comprobar.",
    "Quiz yourself": "Ponte a prueba", "Show all answers": "Ver todas las respuestas", "Next lesson": "Siguiente lección",
    "Previous lesson": "Lección anterior", "Done. Mark as not done": "Hecha. Marcar como pendiente", "Mark as done": "Marcar como hecha",
    "Marked as done": "Marcada como hecha", "Marked as not done": "Marcada como pendiente",
    "The lesson audio didn't load. Check your connection, then press play again.":
        "El audio de la lección no cargó. Revisa tu conexión y vuelve a darle play.",
    "Tomorrow: {title}. Sleep on today's phrases; that's when they set.":
        "Mañana: {title}. Duerme con las frases de hoy: es cuando se fijan.",
    "That was the free lesson. Unlock Level 1 and tomorrow's drive is lesson 2.":
        "Esa era la lección gratis. Desbloquea el nivel 1 y el camino de mañana será la lección 2.",
    "That was the very last lesson. You did it: the whole course, out loud.":
        "Esa fue la última lección. Lo lograste: el curso entero, en voz alta.",
    "Play": "Reproducir", "Pause": "Pausa", "Back 10 seconds": "Atrás 10 segundos", "Forward 10 seconds": "Adelante 10 segundos",
    "Position in the lesson": "Posición en la lección", "Intro": "Introducción", "Part {n} of 3": "Parte {n} de 3",
    "Pep talk": "Ánimo", "Wrap-up": "Cierre", "Car mode": "Modo carro", "Exit car mode": "Salir del modo carro", "Speed": "Velocidad",
    "Tap anywhere big to play or pause. Eyes on the road.": "Toca el botón grande para pausar o seguir. La vista en el camino.",
    "This lesson's audio is on its way": "El audio de esta lección está en camino",
    "The lessons are being uploaded. Try again a little later: your place in the course is saved.":
        "Estamos subiendo las lecciones. Vuelve a intentarlo un poco más tarde: tu lugar en el curso está guardado.",
    "Lesson done. Well spoken!": "Lección terminada. ¡Bien dicho!", "Back to the library": "Volver a la biblioteca",
    "Today's new phrases": "Las frases nuevas de hoy", "Culture moment": "Momento cultural", "Take it with you": "Llévatela",
    "Download the MP3": "Descargar el MP3", "Download the transcript": "Descargar la transcripción", "Lessons": "Lecciones",
    # library
    "Good morning": "Buenos días", "Good afternoon": "Buenas tardes", "Good evening": "Buenas noches",
    "{n} of 150 lessons done": "{n} de 150 lecciones hechas",
    "You've heard the free lesson. Ready for the rest?": "Ya escuchaste la lección gratis. ¿Listo para el resto?",
    "Next up: {title}. Unlock Level 1 to keep going tomorrow morning.":
        "Lo que sigue: {title}. Desbloquea el nivel 1 para seguir mañana temprano.",
    "Resume at {t}": "Seguir en {t}", "Play lesson": "Escuchar la lección", "{done} of {count} done": "{done} de {count} hechas",
    "Lesson 1 is free. Unlock Level 1 for the other 29.": "La lección 1 es gratis. Desbloquea el nivel 1 para las otras 29.",
    "Locked. Lesson titles are here so you can see what's coming.": "Bloqueado. Ves los títulos para saber lo que viene.",
    "You finished all 150 lessons.": "Terminaste las 150 lecciones.",
    "That's about 112 hours of speaking out loud. Pick any lesson to keep it fresh, or try the other direction with a friend.":
        "Son unas 112 horas hablando en voz alta. Elige cualquier lección para mantenerlo fresco, o prueba el otro sentido con un amigo.",
    "stolen minutes this week": "minutos robados esta semana", "day streak": "días seguidos", "lessons done": "lecciones hechas",
    "The last two weeks. A day counts once you've listened for a minute.":
        "Las últimas dos semanas. Un día cuenta en cuanto escuchas un minuto.",
    "Unlock the rest of the course": "Desbloquea el resto del curso",
    # trip length, thinking time, never lose your place (2026-11-20)
    "How long is your trip?": "¿Cuánto dura tu trayecto?", "15 min": "15 min", "30 min": "30 min",
    "Whole lesson": "Lección completa", "Thinking time": "Tiempo para pensar", "Normal": "Normal", "+2 s": "+2 s", "+4 s": "+4 s",
    "Your turn: say it out loud": "Te toca: dilo en voz alta", "Part {n} next": "Sigue la parte {n}",
    "Part {n} of 3 next": "Sigue la parte {n} de 3",
    "Part {n} of 3 next. It opens with a pep talk.": "Sigue la parte {n} de 3. Empieza con unas palabras de ánimo.",
    "Stops at the next pep talk, about 15 minutes in, so the trip ends on a clean break.":
        "Se detiene en el siguiente ánimo, a unos 15 minutos, para que el trayecto termine en una pausa limpia.",
    "Plays through one pep talk and stops at the next, about 30 minutes in.":
        "Pasa un ánimo y se detiene en el siguiente, a unos 30 minutos.",
    "Plays the whole 45 minutes.": "Suenan los 45 minutos completos.",
    "After each question the audio waits {n} more seconds for you while the ring fills.":
        "Después de cada pregunta, el audio te espera {n} segundos más mientras se llena el círculo.",
    "Trip done, at a clean break. Part {n} of 3 is next and opens with a pep talk.":
        "Trayecto terminado, en una pausa limpia. Sigue la parte {n} de 3 y empieza con unas palabras de ánimo.",
    # weekly goal + rest day
    "minutes today": "minutos hoy", "Weekly goal in minutes": "Meta semanal en minutos",
    "{n} of {goal} stolen minutes this week": "{n} de {goal} minutos robados esta semana",
    "Goal reached. Every minute from here is a bonus.": "Meta cumplida. Cada minuto de aquí en adelante es extra.",
    "A fresh week. One trip gets the ring moving.": "Semana nueva. Un trayecto pone el círculo en marcha.",
    "{n} minutes to go.": "Faltan {n} minutos.",
    "Your goal is kept on this device for now.": "Por ahora tu meta se guarda en este dispositivo.",
    "Rest day used: streak safe. Listen tomorrow to keep it going.":
        "Día de descanso usado: tu racha está a salvo. Escucha mañana para seguir.",
    "One rest day a week: miss a day and your streak waits for you.":
        "Un día de descanso por semana: si faltas un día, tu racha te espera.",
    # profile
    "Save": "Guardar", "Saved": "Guardado", "Email me a reset link": "Envíame un enlace para cambiarla", "member since": "miembro desde",
    "Please tell us your name.": "Dinos tu nombre, por favor.", "Your courses": "Tus cursos",
    "Nothing bought yet. Lesson 1 of each course is free with your account.":
        "Todavía no compraste nada. La lección 1 de cada curso es gratis con tu cuenta.",
    "How we greet you": "Cómo te saludamos", "Language of the app": "Idioma de la app", "Language": "Idioma",
    "Follow your device, or pick one.": "Sigue a tu dispositivo, o elige uno.",
    "We'll email you a link to choose a new one.": "Te enviaremos un enlace para elegir una nueva.",
    "Privacy &amp; Terms, and your data": "Privacidad, condiciones y tus datos",
    # thanks
    "Unlocking your lessons": "Abriendo tus lecciones",
    "Stripe has your payment. This usually takes a few seconds.": "Stripe ya tiene tu pago. Normalmente tarda unos segundos.",
    "Almost there": "Casi listo",
    "Your payment went through, but the unlock is taking longer than usual. It will appear in your library shortly. If it hasn't within an hour, write to arkvital@outlook.com and we'll sort it out the same day.":
        "Tu pago se hizo, pero la apertura está tardando más de lo normal. Aparecerá en tu biblioteca en breve. Si no aparece en una hora, escribe a arkvital@outlook.com y lo resolvemos el mismo día.",
    "You're in. Welcome to Spoken Miles.": "Ya estás dentro. Bienvenido a Spoken Miles.",
    "Every level is unlocked. Your next lesson is waiting in the library.": "Todos los niveles están abiertos. Tu próxima lección te espera en la biblioteca.",
    "All 30 lessons of Level 1 are yours. Tomorrow's drive is lesson 2.": "Las 30 lecciones del nivel 1 son tuyas. El camino de mañana es la lección 2.",
    "Play my next lesson": "Escuchar mi próxima lección",
    # server messages
    "This lesson is locked.": "Esta lección está bloqueada.",
    "You already own this. It's in your library.": "Ya lo tienes. Está en tu biblioteca.",
    "That isn't something we sell.": "Eso no es algo que vendamos.",
    "That email doesn't look right. Check it and try again.": "Ese correo no parece correcto. Revísalo y vuelve a intentarlo.",
    "There's no such course.": "Ese curso no existe.",
    "That's a lot of sign-ups from one browser. Please try again later.": "Son muchos registros desde un mismo navegador. Vuelve a intentarlo más tarde.",
    "That lesson doesn't exist.": "Esa lección no existe.",
    "Please use at least 2 characters for your name.": "Usa al menos 2 letras para tu nombre.",
    "That didn't work.": "Eso no funcionó.",
    "An account with that email already exists. Try signing in.": "Ya hay una cuenta con ese correo. Prueba a entrar.",
    "Please confirm your email first. Check your inbox for the link.": "Primero confirma tu correo. Busca el enlace en tu bandeja de entrada.",
    "This account is disabled.": "Esta cuenta está desactivada.",
    "Too many wrong attempts. Wait a while, or reset your password.": "Demasiados intentos fallidos. Espera un rato o cambia tu contraseña.",
    "That email and password don't match.": "Ese correo y esa contraseña no coinciden.",
    "Please choose a stronger password.": "Elige una contraseña más segura.",
    "Account created. Check your email for a confirmation link, then sign in.": "Cuenta creada. Busca el enlace de confirmación en tu correo y luego entra.",
    "If that email has an account, a reset link is on its way.": "Si ese correo tiene una cuenta, el enlace ya va en camino.",
    "Google sign-in was cancelled.": "Se canceló la entrada con Google.",
    "Please enter a valid email address.": "Escribe un correo válido.",
    "Please choose a password of at least 8 characters.": "Elige una contraseña de al menos 8 caracteres.",
    "Please enter your password.": "Escribe tu contraseña.",
    # Spoken Miles (2026-11-23): courses, downloads, gifts
    "Offline": "Sin conexión", "Level": "Nivel", "{n} lessons · {size}": "{n} lecciones · {size}", "{n} saved": "{n} guardadas",
    "Save level": "Guardar nivel", "Remove": "Quitar", "MP3 files": "Archivos MP3", "Lessons {range}": "Lecciones {range}",
    "saved": "guardadas", "Cancel": "Cancelar", "Unlock": "Desbloquear",
    "Remove this level's saved lessons from this phone? You can save them again any time.":
        "¿Quitar de este teléfono las lecciones guardadas de este nivel? Puedes volver a guardarlas cuando quieras.",
    "one time, lifetime access": "un solo pago, acceso de por vida",
    "Every language · Spanish, French, Italian": "Todos los idiomas · español, francés, italiano",
    "Get every language": "Quiero todos los idiomas",
    "Stream, save offline, or download the MP3s": "Escúchalas en línea, guárdalas sin conexión o descarga los MP3",
    "Spanish, French and Italian: all five levels of each": "Español, francés e italiano: los cinco niveles de cada uno",
    "450 lessons, 336 hours of speaking": "450 lecciones, 336 horas hablando",
    "Switch languages any time, progress kept for each": "Cambia de idioma cuando quieras; se guarda tu avance en cada uno",
    "Less than two complete courses": "Menos que dos cursos completos",
    "About the price of two complete courses": "Más o menos el precio de dos cursos completos",
    "Less than buying the five levels one by one": "Menos que comprar los cinco niveles uno por uno",
    "Level {n} · 30 lessons": "Nivel {n} · 30 lecciones", "Get Level {n}": "Quiero el nivel {n}", "Give Level {n}": "Regalar el nivel {n}",
    "The rest of the course · {count} levels": "El resto del curso · {count} niveles",
    "your levels already add up to the course price": "tus niveles ya suman el precio del curso",
    "the levels you own count toward it": "los niveles que ya tienes cuentan",
    "Unlock Level {n} free": "Desbloquear el nivel {n} gratis",
    "Unlock Level {n} to hear this lesson": "Desbloquea el nivel {n} para escuchar esta lección",
    "All 30 lessons of Level {n} are yours. Your next lesson is waiting in the library.":
        "Las 30 lecciones del nivel {n} son tuyas. Tu próxima lección te espera en la biblioteca.",
    "One level": "Un nivel",
    "Every language": "Todos los idiomas", "Play {title}": "Reproducir {title}",
    "Remove from this phone": "Quitar de este teléfono",
    "Pay once. Lifetime access. Listen anywhere, even with no signal.":
        "Pagas una vez. Acceso de por vida. Escucha donde sea, incluso sin señal.",
    "Spanish": "Español", "French": "Francés", "Italian": "Italiano", "English": "Inglés",
    "Buying for someone else?": "¿Es para otra persona?", "Give it as a gift": "Regálalo",
    "One payment, lifetime access. No subscription, nothing to cancel.":
        "Un solo pago, acceso de por vida. Sin suscripción, nada que cancelar.",
    "Lessons unlock the moment you pay: stream them, save them on your phone for drives with no signal, or download the MP3s.":
        "Las lecciones se abren en cuanto pagas: escúchalas en línea, guárdalas en tu teléfono para los viajes sin señal o descarga los MP3.",
    "This browser can't keep lessons offline. Stream them, or download the MP3 files.":
        "Este navegador no puede guardar lecciones sin conexión. Escúchalas en línea o descarga los archivos MP3.",
    "You're offline. Your saved lessons still play.": "Estás sin conexión. Tus lecciones guardadas se siguen escuchando.",
    "Lesson audio isn't connected yet, so nothing can be saved.": "El audio de las lecciones aún no está conectado, así que no se puede guardar nada.",
    "{n} lessons saved ({size})": "{n} lecciones guardadas ({size})",
    "About {free} free for Spoken Miles on this device.": "Unos {free} libres para Spoken Miles en este dispositivo.",
    "Every lesson you own is already saved.": "Todas tus lecciones ya están guardadas.",
    "Save {n} lessons ({size}) on this phone? Use Wi-Fi if you can.":
        "¿Guardar {n} lecciones ({size}) en este teléfono? Usa wifi si puedes.",
    "Save them": "Guardarlas", "Saving…": "Guardando…", "Saved {done} of {total} ({size})": "Guardadas {done} de {total} ({size})",
    "{n} lessons didn't save. Check your connection and try again.": "{n} lecciones no se guardaron. Revisa tu conexión y vuelve a intentarlo.",
    "Removed from this phone.": "Se quitó de este teléfono.",
    "Downloading {n} MP3 files. Your browser may ask to allow several downloads.":
        "Descargando {n} archivos MP3. Tu navegador puede pedirte permiso para varias descargas.",
    "On this phone": "En este teléfono", "Put it on your home screen": "Ponlo en tu pantalla de inicio",
    "Opens like an app, full screen, and keeps playing with the screen locked. Play, pause and skip work from the lock screen, your headphones and most car displays.":
        "Se abre como una app, a pantalla completa, y sigue sonando con la pantalla bloqueada. Reproducir, pausar y saltar funcionan desde la pantalla de bloqueo, tus audífonos y la mayoría de las pantallas del carro.",
    'On iPhone: tap Share, then "Add to Home Screen".': 'En iPhone: toca Compartir y luego "Agregar a inicio".',
    'In your browser\'s menu, choose "Install app" or "Add to Home screen".':
        'En el menú de tu navegador, elige "Instalar app" o "Agregar a la pantalla principal".',
    "Saved lessons": "Lecciones guardadas", "Save by level or by pack of 5": "Guarda por nivel o en paquetes de 5",
    "A saved lesson plays from your phone, with no signal and no data. Stream anything you haven't saved.":
        "Una lección guardada suena desde tu teléfono, sin señal y sin datos. Lo que no hayas guardado, escúchalo en línea.",
    "You're offline. Connect to open your gift.": "Estás sin conexión. Conéctate para abrir tu regalo.",
    "We can't find that gift code. Check the letters on the card.": "No encontramos ese código. Revisa las letras de la tarjeta.",
    "For {name}": "Para {name}", "For you": "Para ti", "From {name}": "De {name}",
    "This gift was refunded, so it can't be opened any more.": "Este regalo se reembolsó, así que ya no se puede abrir.",
    "This gift has already been opened. If that was you, it's in your library.":
        "Este regalo ya se abrió. Si fuiste tú, está en tu biblioteca.",
    "Type the code from your card.": "Escribe el código de tu tarjeta.",
    "Your gift is open. Enjoy the ride!": "Tu regalo está abierto. ¡Buen viaje!",
    "A language for the road": "Un idioma para el camino", "The code on your card": "El código de tu tarjeta",
    "Make my free account to open it": "Crear mi cuenta gratis para abrirlo", "Already have an account?": "¿Ya tienes cuenta?",
    "45-minute audio lessons you answer out loud. Made for the car.": "Lecciones de audio de 45 minutos que respondes en voz alta. Hechas para el carro.",
    "Stream them, or save them to your phone for drives with no signal.": "Escúchalas en línea o guárdalas en tu teléfono para los viajes sin señal.",
    "Yours for life. No subscription, nothing to pay.": "Tuyo de por vida. Sin suscripción, nada que pagar.",
    "Your gift is ready": "Tu regalo está listo",
    "Add their name and a message, then print the card or send them the link.":
        "Agrega su nombre y un mensaje, luego imprime la tarjeta o envíale el enlace.",
    "Make the gift card": "Hacer la tarjeta de regalo",
    # New Dawn 2026-12-26: before you drive, passenger mode, parked review, mile log, trip pack, car guide, dated gifts
    "This lesson was saved on your phone before exact trips existed, so it stops at a pep talk. Save it again on the Offline page to stop where you want.": "Esta lección se guardó en tu teléfono antes de que existieran los trayectos exactos, así que para en una pausa de ánimo. Guárdala otra vez en la página Sin conexión para parar donde quieras.",
    "Stops between two phrases after about {n} minutes and keeps your place. If the lesson ends sooner, the next one starts.": "Para entre dos frases a los {n} minutos, más o menos, y guarda tu lugar. Si la lección termina antes, empieza la siguiente.",
    "Plays the whole lesson.": "Suena la lección completa.",
    "We didn't catch a number. Type it instead.": "No entendimos ningún número. Mejor escríbelo.",
    "I have this many minutes": "Tengo estos minutos",
    "Time to answer": "Tiempo para responder", "Shorter": "Más corto", "+6 s": "+6 s", "Speed of the voices": "Velocidad de las voces",
    "Who is in the car?": "¿Quién va en el carro?", "Just me": "Solo yo", "Two of us, taking turns": "Dos, por turnos",
    "The car's next and back buttons": "Los botones de siguiente y anterior del carro", "One phrase": "Una frase", "10 seconds": "10 segundos",
    "Set this while you're parked. You are responsible for driving safely: if the road needs you, just listen, or pause.": "Ajusta esto con el carro parado. Manejar con seguridad es tu responsabilidad: si el camino te necesita, solo escucha o pon pausa.",
    "5 minutes less": "5 minutos menos", "5 minutes more": "5 minutos más",
    "Say how many minutes (understood on this device, nothing is sent)": "Di cuántos minutos (se entiende en este dispositivo, no se envía nada)",
    "Slower": "Más lento", "Faster": "Más rápido", "{n} minutes": "{n} minutos",
    "Six lessons of about 12 minutes: restaurant, hotel, directions, transport, shops, help": "Seis lecciones de unos 12 minutos: restaurante, hotel, direcciones, transporte, tiendas, ayuda",
    "For a trip that starts soon": "Para un viaje que empieza pronto", "Separate from the course levels": "Aparte de los niveles del curso",
    "{n} minutes, {p} phrases.": "{n} minutos, {p} frases.",
    "Listening. Press the buttons on your steering wheel or on the car's screen.": "Escuchando. Presiona los botones del volante o de la pantalla del carro.",
    "Stop the test": "Terminar la prueba", "Button test": "Prueba de botones", "Start the test": "Empezar la prueba",
    "The sample didn't load. Check your connection and try again.": "La muestra no cargó. Revisa tu conexión y vuelve a intentarlo.",
    "{button} works.": "{button} funciona.",
    "Test stopped. The buttons that lit up work with your lessons too.": "Prueba terminada. Los botones que se encendieron también funcionan con tus lecciones.",
    "Five minutes, once, while you're parked. After that you press play and drive.": "Cinco minutos, una sola vez, con el carro parado. Después le das play y manejas.",
    "Connect the sound": "Conecta el sonido",
    "Bluetooth is the simple way: pair your phone with the car, choose Bluetooth or Phone as the source, and play a lesson. A cable or an aux lead works too. If your car has CarPlay or Android Auto, sound from the browser usually comes out of the car's speakers as well.": "Lo más sencillo es Bluetooth: empareja tu teléfono con el carro, elige Bluetooth o Teléfono como fuente y pon una lección. También sirve un cable, incluso auxiliar. Si tu carro tiene CarPlay o Android Auto, el sonido del navegador normalmente también sale por los altavoces del carro.",
    "Know what your car's screen will show": "Qué verás en la pantalla del carro",
    "Spoken Miles runs in your phone's browser. It is not a CarPlay or Android Auto app, so you won't find its icon on the car's screen. Many cars show the lesson's title and work with their play, pause, next and back buttons; some don't. The test below tells you about yours.": "Spoken Miles funciona en el navegador de tu teléfono. No es una app de CarPlay ni de Android Auto, así que no verás su ícono en la pantalla del carro. Muchos carros muestran el título de la lección y funcionan con sus botones de play, pausa, siguiente y anterior; otros no. La prueba de abajo te dice cómo es el tuyo.",
    "Try your car's buttons": "Prueba los botones de tu carro",
    "Start the test, then press play, pause, next and back in the car. Each one that reaches the lesson lights up.": "Empieza la prueba y presiona play, pausa, siguiente y anterior en el carro. Cada botón que llega a la lección se enciende.",
    "Next": "Siguiente", "Back": "Anterior",
    "In a lesson, back says the phrase again and saves it for your parked review, and next goes to the next phrase. You can change that under Before you drive.": "En una lección, anterior repite la frase y la guarda para tu repaso, y siguiente pasa a la próxima frase. Puedes cambiarlo en Antes de manejar.",
    "Have a plan for no signal": "Ten un plan por si no hay señal",
    "Save tomorrow's lesson on the Offline page. It then plays from the phone: tunnels, the countryside, a car park.": "Guarda la lección de mañana en la página Sin conexión. Así suena desde el teléfono: túneles, carreteras, un estacionamiento.",
    "Save a lesson": "Guardar una lección",
    "No phone sound in the car? Use the MP3 files": "¿El carro no reproduce el sonido del teléfono? Usa los MP3",
    "Every lesson you own is also a plain MP3. Put the files on a USB stick, or in a music app on your phone that does have CarPlay or Android Auto. You keep the lessons; saving phrases and picking up where you stopped only work here.": "Cada lección que tienes también es un MP3 normal. Pon los archivos en una memoria USB o en una app de música que sí tenga CarPlay o Android Auto. Las lecciones son las mismas; guardar frases y seguir donde ibas solo funciona aquí.",
    "Then put the phone away": "Y guarda el teléfono",
    "Set your minutes, press Car mode, and put the phone in its holder or out of reach before you move. The lesson never needs your eyes. You are responsible for driving safely and for the phone rules where you drive.": "Pon tus minutos, toca Modo carro y deja el teléfono en su soporte o fuera de tu alcance antes de arrancar. La lección nunca necesita tus ojos. Manejar con seguridad y cumplir las normas sobre teléfonos de tu zona es tu responsabilidad.",
    "The {n} phrases of this lesson": "Las {n} frases de esta lección", "This lesson is part of the trip pack": "Esta lección es parte del paquete de viaje",
    "Here's a taste: its first 3 phrases. The pack is one payment, and yours to keep.": "Una muestra: sus 3 primeras frases. El paquete es un solo pago, y es tuyo.",
    "Trip done. You stopped between two phrases: press play and the lesson goes on from here.": "Trayecto terminado. Paraste entre dos frases: dale play y la lección sigue desde aquí.",
    "Every line of this level checked by {name}": "Cada frase de este nivel fue revisada por {name}",
    "Eyes on the road. You are responsible for driving safely.": "La vista en el camino. Manejar con seguridad es tu responsabilidad.",
    "Again": "Otra vez", "Save this phrase": "Guardar esta frase", "Saved for later": "Guardada para después", "Say it after the voice": "Repítela después de la voz",
    "Driver answers": "Responde quien maneja", "Passenger answers": "Responde quien acompaña", "Say it together": "Díganla juntos", "Trip done": "Trayecto terminado",
    "Your saved phrases are waiting. Go over them once you're parked.": "Tus frases guardadas te esperan. Repásalas cuando estés con el carro parado.",
    "Before you drive": "Antes de manejar", "Set up in your car": "Prepáralo en tu carro", "How passenger mode works": "Cómo funciona el modo acompañante",
    "Six short lessons for a trip that starts soon": "Seis lecciones cortas para un viaje que empieza pronto",
    "{n} saved phrases waiting": "Frases guardadas que te esperan: {n}", "Phrases you save while driving wait here": "Aquí te esperan las frases que guardas al manejar",
    "Behind you: {done} lessons of Level {n}. Ahead: {left}.": "Ya recorriste {done} lecciones del nivel {n}. Te quedan {left}.",
    "Time to answer, speed, passenger mode": "Tiempo para responder, velocidad, modo acompañante",
    "Trip pack": "Paquete de viaje", "Parked review": "Repaso con el carro parado", "Mile log": "Registro de millas",
    "Minutes per language, and a card to share": "Minutos por idioma y una tarjeta para compartir", "Passenger mode": "Modo acompañante",
    "Two people, one lesson, taking turns": "Dos personas, una lección, por turnos", "Bluetooth, buttons and a plan for no signal": "Bluetooth, botones y un plan sin señal", "More": "Más",
    "Kilometres or miles": "Kilómetros o millas", "miles": "millas", "about {n} {unit}, going by your usual trip": "unos {n} {unit}, según tu trayecto habitual",
    "All languages": "Todos los idiomas", "Which language is on the card": "Qué idioma aparece en la tarjeta",
    "of speaking {lang} out loud, on the road": "de hablar {lang} en voz alta, en el camino",
    "of speaking new languages out loud, on the road": "de hablar idiomas nuevos en voz alta, en el camino",
    "The picture is in your downloads.": "La imagen está en tus descargas.",
    "No minutes yet. Your first lesson starts the log.": "Todavía no hay minutos. Tu primera lección abre el registro.",
    "minutes listened": "minutos escuchados", "minute listened": "minuto escuchado", "1 minute": "1 minuto", "Your usual trip": "Tu trayecto habitual",
    "The minutes are counted by the player. The distance is your own estimate: type a trip you often make and we do the sum. Your location is never used.": "El reproductor cuenta los minutos. La distancia es tu propia estimación: escribe un trayecto que haces a menudo y nosotros hacemos la cuenta. Nunca se usa tu ubicación.",
    "How far": "Distancia", "Unit": "Unidad", "How many minutes": "Cuántos minutos", "A name on it (optional)": "Un nombre (opcional)",
    "The card is drawn on this device. There is no name or place on it unless you type one.": "La tarjeta se dibuja en este dispositivo. No lleva nombre ni lugar, salvo el que tú escribas.",
    "{n} phrases are waiting. This page asks you to read and tap, so it is only for a parked car.": "Frases que te esperan: {n}. En esta página hay que leer y tocar, así que es solo para cuando el carro está parado.",
    "This page asks you to read and tap, so it is only for a parked car.": "En esta página hay que leer y tocar, así que es solo para cuando el carro está parado.",
    "{n} phrases, about {m} minutes": "Frases: {n}, unos {m} min", "{n} more wait for next time.": "Para la próxima quedan {n}.",
    "You saved it": "La guardaste", "You asked for it again": "Pediste oírla otra vez", "{n} times": "{n} veces",
    "That didn't save. Check your connection and try again.": "No se guardó. Revisa tu conexión y vuelve a intentarlo.",
    "Thank you. We'll listen to that line and you'll see the answer here.": "Gracias. Escucharemos esa frase y verás la respuesta aquí.",
    "We take your word for it: your location is never asked for or used.": "Confiamos en tu palabra: nunca pedimos ni usamos tu ubicación.",
    "Nothing to go over yet.": "Todavía no hay nada que repasar.",
    "In a lesson, press Save this phrase, or Again. In the car, the back button on your steering wheel does the same as Again. The phrases then wait for you here.": "En una lección, toca Guardar esta frase u Otra vez. En el carro, el botón de anterior del volante hace lo mismo que Otra vez. Las frases te esperan aquí.",
    "What sounded wrong?": "¿Qué sonó mal?",
    "We already know the lesson and the second. Only your words are sent, never a recording of your voice.": "Ya sabemos la lección y el segundo. Solo se envían tus palabras, nunca una grabación de tu voz.",
    "That's the list. Drive on when you're ready.": "Eso es todo. Sigue tu camino cuando quieras.", "Lines you told us about": "Frases que nos señalaste",
    "Our French course teaches the French of France. We're writing a separate one for Québec, with its own words, its own situations and a voice from Québec.": "Nuestro curso de francés enseña el francés de Francia. Estamos escribiendo otro para Quebec, con sus propias palabras, sus propias situaciones y una voz de Quebec.",
    "the corner shop": "la tienda de la esquina", "breakfast, lunch and dinner": "el desayuno, el almuerzo y la cena", "the weekend": "el fin de semana", "to go shopping": "ir de compras", "an email": "un correo electrónico",
    "Would you take it?": "¿Lo tomarías?",
    "It has no date and no price yet, and there is nothing to buy. If you want it, leave your email and we write once, when there is a lesson to hear.": "Todavía no tiene fecha ni precio, y no hay nada que comprar. Si lo quieres, deja tu correo y te escribiremos una vez, cuando haya una lección para escuchar.",
    "Hear the French of France course": "Escuchar el curso de francés de Francia",
    "A gift is waiting for {name}": "Hay un regalo esperando a {name}", "A gift is waiting for you": "Hay un regalo esperándote",
    "It opens on {when}, your time ({tz}).": "Se abre el {when}, en tu hora ({tz}).",
    "Keep this link and come back then. Nobody can open it before that.": "Guarda este enlace y vuelve ese día. Nadie puede abrirlo antes.",
    "Voice message": "Mensaje de voz", "Your six trip lessons are ready.": "Tus seis lecciones de viaje están listas.",
    "Passenger mode is on. Pick a lesson and press play.": "El modo acompañante está activado. Elige una lección y dale play.",
    "A voice says who answers. The driver takes one phrase, the passenger the next, and new phrases you say together. Nobody touches the phone.": "Una voz dice quién responde. Una frase le toca a quien maneja, la siguiente a quien acompaña, y las nuevas las dicen juntos. Nadie toca el teléfono.",
    "Driver.": "Quien maneja.", "The voice asks for a phrase you've met before. The driver says it.": "La voz pide una frase que ya conocen. La dice quien maneja.",
    "Passenger.": "Quien acompaña.", "The next one is for the passenger. The driver keeps listening, and that counts as practice too.": "La siguiente le toca a quien acompaña. Quien maneja sigue escuchando, y eso también es práctica.",
    "Together.": "Juntos.", "A new phrase: you both repeat it out loud.": "Una frase nueva: los dos la repiten en voz alta.",
    "Turn it off again under Before you drive. The driver is responsible for driving safely, so the driver may always stay silent.": "Se desactiva en Antes de manejar. Quien maneja es responsable de la seguridad, así que siempre puede quedarse en silencio.",
    "Six lessons before you fly: {lang}": "Seis lecciones antes de volar: {lang}",
    "Leaving in a few weeks? Six lessons of about 12 minutes, only for the situations you'll be in. Same method: you hear it, you say it, you hear the answer.": "¿Te vas en unas semanas? Seis lecciones de unos 12 minutos, solo para las situaciones que vas a vivir. El mismo método: la escuchas, la dices, escuchas la respuesta.",
    "Separate from the course: it doesn't unlock course levels, and buying it doesn't change their price.": "Aparte del curso: no desbloquea niveles, y comprarlo no cambia su precio.",
    "Not on sale yet": "Todavía no está a la venta", "Leave your email and we write once, the day it is. Nothing else.": "Deja tu correo y te escribiremos una vez, el día que lo esté. Nada más.",
    "Parked review": "Repaso con el carro parado", "I'm parked, start": "Estoy parado, empezar", "Got it": "Ya la sé", "Keep it": "Dejarla en la lista", "Hear it again": "Escucharla otra vez",
    "The audio of these lessons is not connected yet, so you can only read them.": "El audio de estas lecciones todavía no está conectado, así que solo puedes leerlas.",
    "Something is wrong with this line": "Algo está mal en esta frase", "Send it": "Enviar", "Go over the rest": "Repasar el resto", "The ending is cut off": "Se corta el final",
    "Listen": "Escucha", "The answer": "La respuesta", "This phrase's audio didn't load.": "El audio de esta frase no cargó.",
    "Fixed": "Corregida", "Checked: it's right": "Revisada: está bien", "We have it": "La tenemos",
    "Your mile log": "Tu registro de millas", "Work it out": "Calcular", "Forget my usual trip": "Olvidar mi trayecto habitual", "Share or save the picture": "Compartir o guardar la imagen", "Show the distance": "Mostrar la distancia",
    "Two people, one lesson": "Dos personas, una lección", "Switch it on for my lessons": "Activarlo en mis lecciones",
    "It's yours. Pick a lesson.": "Es tuyo. Elige una lección.", "Get the trip pack": "Conseguir el paquete de viaje", "Trip pack · 6 short lessons": "Paquete de viaje · 6 lecciones cortas", "Tell me": "Avísame", "You're on the list. We'll write once.": "Ya estás en la lista. Te escribiremos una vez.",
    "French the way Montréal says it": "El francés como se habla en Montreal", "I'd take it": "Yo lo tomaría", "Noted. We'll write once, when there is a lesson to hear.": "Anotado. Te escribiremos una vez, cuando haya una lección para escuchar.",
    "Open your gift": "Abre tu regalo", "Find my gift": "Buscar mi regalo", "Open my gift": "Abrir mi regalo", "Play the voice message": "Escuchar el mensaje de voz",
    "Tell us in a few words what sounded wrong.": "Cuéntanos en pocas palabras qué sonó mal.", "That's a lot of reports at once. Please try again in a while.": "Son muchos avisos de una vez. Vuelve a intentarlo en un rato.",
    "That phrase isn't on your list any more.": "Esa frase ya no está en tu lista.", "Use numbers: how far, and how many minutes.": "Usa números: la distancia y cuántos minutos.",
    "That's faster than a normal drive. Check the distance and the minutes.": "Eso es más rápido que un viaje normal. Revisa la distancia y los minutos.",
    "The trip pack isn't on sale yet.": "El paquete de viaje todavía no está a la venta.", "This gift isn't open yet. Come back on the day it says.": "Este regalo todavía no se abre. Vuelve el día que indica.",
    "There's no voice message on this gift.": "Este regalo no tiene mensaje de voz.", "This gift isn't open yet.": "Este regalo todavía no se abre.", "Too many tries. Please wait a little and try again.": "Demasiados intentos. Espera un poco y vuelve a intentarlo.",
}


def main():
    f = ROOT / "theme" / "assets" / "sb-i18n.js"
    js = f.read_text(encoding="utf-8")
    head = js.split("window.SB_I18N = ", 1)[0]
    body = json.dumps(dict(sorted(ES.items())), ensure_ascii=False, indent=1)
    f.write_bytes((head + "window.SB_I18N = " + body + ";\n").encode("utf-8"))
    print("wrote %d entries" % len(ES))
    sys.exit(subprocess.call([sys.executable, str(ROOT / "tools" / "i18n_keys.py")]))


if __name__ == "__main__":
    main()
