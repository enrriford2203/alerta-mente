# -*- coding: utf-8 -*-
"""
ALERTA-MENTE - Aplicacion de escritorio nativa en Python.
No utiliza HTML, JavaScript, Electron, navegador ni paquetes externos.
Requiere Python 3 con Tkinter (incluido normalmente en Windows).
Ejecutar: python ALERTA_MENTE_PYTHON.py
"""
from __future__ import annotations

import hashlib
import json
import re
import secrets
import unicodedata
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

APP_NAME = "ALERTA-MENTE"
VERSION = "2.1.7"
INITIAL_PASSWORD = "AlertaMente2026!"
MAX_TEXT = 5000


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = re.sub(r"[^a-z0-9ñ ]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def has_any(text: str, phrases) -> bool:
    normalized = normalize(text)
    for phrase in phrases:
        p = normalize(phrase)
        if p and re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", normalized):
            # Evita que una negacion cercana convierta una frase negada en señal positiva.
            before = normalized[:re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", normalized).start()]
            if re.search(r"\b(no|nunca|jamas|ya no)\s+(?:\w+\s+){0,2}$", before):
                continue
            return True
    return False


def find_matches(text: str, phrases) -> list[str]:
    normalized = normalize(text)
    found = []
    for phrase in phrases:
        p = normalize(phrase)
        if not p:
            continue
        match = re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", normalized)
        if not match:
            continue
        # No contar una señal si esta claramente negada antes de la frase.
        preceding = normalized[:match.start()].split()[-4:]
        if p.split()[0] not in {"no", "nunca", "jamas"} and any(
            word in {"no", "nunca", "jamas"} for word in preceding
        ):
            continue
        found.append(phrase)
    return found

POSITIVE = [
    "me siento bien", "me siento muy bien", "me siento de poca madre", "estoy feliz", "me siento feliz",
    "estoy contento", "estoy contenta", "me siento tranquilo", "me siento tranquila",
    "me siento en paz", "estoy orgulloso", "estoy orgullosa", "me siento motivado",
    "me siento motivada", "tengo esperanza", "me fue bien", "me siento alegre",
    "me siento satisfecho", "me siento satisfecha", "estoy emocionado",
    "estoy emocionada", "calificaciones aprobatorias", "mis calificaciones fueron aprobatorias",
    "saque buenas calificaciones", "obtuve buenas calificaciones", "aprobe el examen",
]
NEGATIVE = [
    "me siento mal", "me siento muy mal", "me siento horrible", "me siento fatal",
    "me siento triste", "estoy triste", "me siento deprimido", "me siento deprimida",
    "entre en depresion", "tengo depresion", "sufro depresion", "tengo ansiedad",
    "siento ansiedad", "estoy ansioso", "estoy ansiosa", "tengo miedo",
    "me siento solo", "me siento sola", "me siento vacio", "me siento vacia",
    "no puedo mas", "estoy desesperado", "estoy desesperada", "me siento destrozado",
    "me siento destrozada", "ando que me lleva la chingada", "me siento de la verga",
    "estoy agotado", "estoy agotada", "no tengo ganas de nada",
    "nada me interesa", "no disfruto nada", "me siento sobrepasado", "me siento sobrepasada",
    "me siento rechazado", "me siento rechazada", "me siento culpable",
]
DEPRESSION = [
    "depresion", "deprimido", "deprimida", "tristeza profunda", "no disfruto nada",
    "nada me ilusiona", "perdi el interes", "me siento sin esperanza",
    "no tengo ganas de vivir", "me siento vacio", "me siento vacia",
]
ANXIETY = [
    "ansiedad", "ataque de panico", "ataques de panico", "no puedo dejar de preocuparme",
    "me preocupo por todo", "mi mente no se apaga", "siento que algo malo va a pasar",
    "tengo miedo todo el tiempo", "estoy muy nervioso", "estoy muy nerviosa",
    "estoy preocupado por reprobar", "estoy preocupada por reprobar",
    "me preocupa reprobar", "tengo miedo de reprobar", "temo reprobar",
    "me preocupa perder mis materias", "estoy preocupado por mis materias",
    "estoy preocupada por mis materias", "me angustia reprobar",
]
URGENT = [
    "pensamientos suicidas", "ideas suicidas", "quiero suicidarme",
    "quiero quitarme la vida", "quiero hacerme dano", "quiero lastimarme",
    "pensamientos de hacerme dano", "no quiero seguir viviendo",
]
STRESS = [
    "estoy estresado", "estoy estresada", "mucha presion", "todo se me viene encima",
    "tengo demasiadas responsabilidades", "no puedo con todo", "me siento al limite",
    "me cuesta concentrarme", "no puedo organizarme", "me siento agotado",
    "estoy preocupado por reprobar", "estoy preocupada por reprobar",
    "me preocupa reprobar", "tengo miedo de reprobar", "temo reprobar",
    "me preocupa perder mis materias", "estoy preocupado por mis materias",
    "estoy preocupada por mis materias", "me angustia reprobar",
]
RELATIONSHIP = [
    "termine con mi novio", "termine con mi novia", "termine mi relacion",
    "me dejo mi novio", "me dejo mi novia", "discuti con mi pareja",
    "problemas con mi pareja", "me siento rechazado", "me siento rechazada",
]
SCHOOL = [
    "me cuesta estudiar", "no entiendo la tarea", "tengo muchas tareas",
    "me cuesta concentrarme", "me va mal en la escuela", "presion academica",
    "reprobar mis materias", "reprobar una materia", "reprobar materias",
    "perder mis materias", "me preocupa reprobar", "temo reprobar",
]
SLEEP = ["no puedo dormir", "me cuesta dormir", "duermo mal", "tengo insomnio", "pesadillas"]
ANGER = [
    "estoy enojado", "estoy enojada", "tengo mucho coraje", "estoy furioso", "estoy furiosa",
    "me hicieron enojar", "me hizo enojar", "me frustra", "me frustra no poder",
    "me frustra que", "me da coraje", "me molesta que", "estoy harto", "estoy harta",
    "me siento frustrado", "me siento frustrada", "siento frustracion",
    "siento enojo", "siento enfado", "enojo cuando", "me enojo cuando",
]
EDUCATION_CONTEXT = [
    "mis alumnos", "mis estudiantes", "los alumnos", "los estudiantes",
    "calificaciones", "reprobar", "oportunidad de pasar", "equipos", "aprendan",
    "atender tiempos", "entregar trabajos", "responsabilidad en clase",
]
LONELY = ["me siento solo", "me siento sola", "nadie me entiende", "no tengo amigos", "me excluyen"]
BULLYING = ["me hacen bullying", "sufro bullying", "me acosan", "se burlan de mi", "me amenazan"]
FAMILY = ["problemas en casa", "mis padres discuten", "violencia familiar", "tengo problemas con mi familia"]
FALL = ["me cai de las escaleras", "me cai", "me he caido", "me golpee", "me resbale"]


def analyze(text: str) -> dict:
    """Analisis orientativo: distingue emociones, situaciones y posibles negaciones."""
    n = normalize(text)
    positive_hits = find_matches(text, POSITIVE)
    negative_hits = find_matches(text, NEGATIVE)
    depression_hits = find_matches(text, DEPRESSION)
    anxiety_hits = find_matches(text, ANXIETY)
    urgent_hits = find_matches(text, URGENT)
    stress_hits = find_matches(text, STRESS)
    relationship_hits = find_matches(text, RELATIONSHIP)
    anger_hits = find_matches(text, ANGER)
    education_hits = find_matches(text, EDUCATION_CONTEXT)

    emotion_groups = {
        "tristeza": ["estoy triste", "me siento triste", "me siento desanimado", "me siento desanimada", "estoy llorando", "siento tristeza", "siento mucha tristeza", "me da tristeza", "me pone triste", "tristeza cuando algo sale mal"],
        "miedo o inseguridad": ["tengo miedo", "estoy asustado", "estoy asustada", "me siento inseguro", "me siento insegura", "tengo miedo de reprobar", "temo reprobar", "siento miedo", "siento miedo cuando", "miedo cuando me preocupa", "me da miedo"],
        "preocupación": ["estoy preocupado", "estoy preocupada", "me preocupa reprobar", "estoy preocupado por reprobar", "estoy preocupada por reprobar", "me angustia reprobar"],
        "enojo o frustración": ANGER + ["siento enojo", "enojo cuando", "me enojo cuando", "me molesta cuando", "siento enfado"],
        "soledad": LONELY,
        "agotamiento": ["estoy agotado", "estoy agotada", "no tengo energia", "me siento sin fuerzas", "estoy cansado", "estoy cansada"],
        "alegría o tranquilidad": ["estoy feliz", "me siento feliz", "estoy contento", "estoy contenta", "me siento tranquilo", "me siento tranquila", "me siento en paz", "siento alegria", "siento amor", "siento tranquilidad", "estoy en un lugar seguro"],
    }
    emotions = [label for label, phrases in emotion_groups.items() if find_matches(text, phrases)]

    situation_groups = [
        ("ruptura o conflicto de pareja", RELATIONSHIP),
        ("dificultad escolar", SCHOOL),
        ("problema familiar", FAMILY),
        ("acoso o intimidación", BULLYING),
        ("dificultad para dormir", SLEEP),
        ("caída o posible lesión", FALL),
        ("situación de enseñanza y evaluación", EDUCATION_CONTEXT),
    ]
    situations = [label for label, phrases in situation_groups if find_matches(text, phrases)]

    normalization_context = has_any(text, ["es normal", "son parte de mi", "son parte de la vida", "no siempre me siento bien", "emociones buenas y malas", "lo importante es no quedarmelas guardadas", "acepto mis emociones"])
    strong_distress = bool(depression_hits or anxiety_hits or stress_hits or urgent_hits)
    mixed_emotions = bool(positive_hits and (negative_hits or anger_hits or has_any(text, ["siento tristeza", "siento miedo", "siento enojo", "tristeza cuando algo sale mal", "miedo cuando algo me preocupa"])))
    explicit_distress = bool(strong_distress or ((negative_hits or anger_hits) and not positive_hits and not normalization_context))
    if urgent_hits or strong_distress:
        category = "MALESTAR"
    elif positive_hits and (normalization_context or not explicit_distress):
        category = "BIENESTAR"
    elif explicit_distress:
        category = "MALESTAR"
    else:
        category = "NEUTRAL"

    signals = []
    if depression_hits:
        signals.append("mención de depresión o tristeza profunda (no equivale a un diagnóstico)")
    if anxiety_hits:
        signals.append("expresiones de ansiedad o preocupación")
    if stress_hits:
        signals.append("señales de estrés o sobrecarga")
    if anger_hits:
        signals.append("expresiones de enojo o frustración")
    if education_hits:
        signals.append("contexto de enseñanza, alumnos o evaluación")
    signals.extend("contexto: " + item for item in situations)
    signals.extend("emoción expresada: " + item for item in emotions)

    if mixed_emotions and normalization_context and not strong_distress:
        empathetic_reading = "El texto reconoce emociones agradables y desagradables como parte normal de la experiencia. También expresa aceptación y una intención de comunicar lo que se siente de manera respetuosa; no hay base suficiente para concluir que exista un malestar significativo."
    elif mixed_emotions:
        empathetic_reading = "El texto combina emociones positivas y difíciles. Una emoción no invalida la otra; conviene considerar el contexto, la intensidad y cuánto tiempo lleva ocurriendo."
    elif explicit_distress and situations and emotions:
        empathetic_reading = ("Mencionas " + ", ".join(situations[:2]) + " y expresas " + ", ".join(emotions[:3]) +
                              ". Parece que esa situación está teniendo un impacto emocional. No puedo saber exactamente cómo lo estás viviendo, pero merece ser escuchado.")
    elif explicit_distress and emotions:
        empathetic_reading = ("Expresas " + ", ".join(emotions[:3]) +
                              ". Parece que algo puede estar pesando en este momento. No necesitas encontrar una explicación perfecta para pedir apoyo.")
    elif situations:
        empathetic_reading = ("El texto menciona " + ", ".join(situations[:3]) +
                              ", pero no explica con claridad cómo te hizo sentir. No conviene asumirlo; sería útil conocer qué emoción te provocó y cuánto te afecta.")
    elif positive_hits:
        empathetic_reading = "El texto expresa una experiencia positiva. Puede ser útil reconocer qué ocurrió y qué te ayudó a sentirte así."
    else:
        empathetic_reading = "Con este texto todavía no es posible entender bien cómo te sientes. Podrías contar qué pasó, qué sentiste y qué es lo que más te preocupa."

    recommendations = []
    def add(item):
        if item not in recommendations:
            recommendations.append(item)

    balanced_normalized = bool(positive_hits and normalization_context and not strong_distress and not urgent_hits)
    if balanced_normalized:
        add("Reconocer alegría, amor, tranquilidad, tristeza, miedo o enojo como emociones humanas normales no significa por sí solo que exista un problema. Puedes observar qué situaciones despiertan cada emoción sin juzgarte.")
        add("Si quieres expresar una emoción difícil, describe qué ocurrió y cómo te sentiste con palabras respetuosas. También puedes mantener las actividades y relaciones que te aportan tranquilidad.")
    else:
        if urgent_hits:
            add("Si esta frase describe algo que te está pasando, busca ahora a una persona adulta de confianza y explícale que necesitas ayuda y compañía.")
            add("Si hay peligro inmediato, llama al 911 en México o pide a una persona cercana que lo haga.")
        else:
        if depression_hits:
            add("La mención de depresión merece atención, pero este programa no puede diagnosticarla. Si describe tu situación, habla con una persona adulta de confianza y solicita orientación profesional.")
        if anxiety_hits:
            add("Escribe qué es exactamente lo que te preocupa y sepáralo en dos columnas: lo que sabes que está ocurriendo y lo que temes que pueda ocurrir. Elige una acción pequeña que sí esté bajo tu control.")
            add("Si la preocupación no te deja concentrarte o se mantiene varios días, cuéntaselo a una persona adulta de confianza y pídele ayuda para decidir el siguiente paso.")
        if relationship_hits:
            add("Por ahora, evita presionarte para resolver toda la situación o enviar mensajes mientras estés muy alterado. Date un momento y piensa qué necesitas: aclarar algo, poner un límite o simplemente tomar distancia.")
            add("Si necesitas hablar con tu expareja, prepara antes una idea concreta de lo que quieres comunicar y busca hacerlo en un momento tranquilo y seguro. No tienes que hacerlo si no te sientes preparado.")
        if anger_hits:
            add("Cuando notes enojo, haz una pausa y espera a sentirte más tranquilo antes de responder. Después identifica qué hecho concreto te molestó y qué necesitas que cambie.")
            add("Si decides hablar del problema, describe la situación sin insultos ni etiquetas y explica qué solución te parecería justa.")
        if education_hits:
            add("Explica al grupo, por escrito si es posible, qué se esperaba, cuáles eran los tiempos y con qué criterios se evaluará el trabajo. Así reduces malentendidos y puedes señalar exactamente qué debe corregirse.")
            add("Para los equipos que no cumplieron, ofrece una retroalimentación breve y concreta: un aspecto que sí lograron, el punto que falta y una acción específica para mejorar. Mantén las mismas reglas y oportunidades para todos.")
            add("Si el tiempo de clase no alcanza, prioriza uno o dos aprendizajes esenciales por sesión y comprueba la comprensión con una pregunta o actividad corta antes de avanzar.")
        if find_matches(text, FALL):
            add("Si la caída ocurrió realmente, avisa a una persona adulta. Si te golpeaste la cabeza, tienes dolor fuerte, mareo, vómitos o dificultad para moverte, busca atención médica cuanto antes.")
        if find_matches(text, SCHOOL):
            if has_any(text, ["reprobar", "reprobar mis materias", "perder mis materias", "me preocupa reprobar", "temo reprobar"]):
                add("Haz una lista de las materias que te preocupan y anota qué trabajo, examen o tema te falta en cada una. Así podrás distinguir qué es urgente y qué todavía puedes recuperar.")
                add("Elige una sola materia para empezar hoy: dedica 20–25 minutos a un tema concreto y después revisa qué entendiste. No intentes estudiar todas las materias al mismo tiempo.")
                add("Pregunta al docente qué actividades cuentan para mejorar tu situación y qué tema conviene repasar primero. Si no sabes cómo acercarte, pide a un familiar o tutor que te ayude a preparar la pregunta.")
            else:
                add("Anota las tareas pendientes con su fecha de entrega y marca solo las dos más urgentes. Empieza por una actividad pequeña y concreta, no por intentar resolver todo a la vez.")
                add("Si no entiendes un tema, señala la duda exacta y consúltala con tu docente o un compañero que pueda explicártela. Pedir una explicación específica suele ser más útil que solo decir que no entiendes nada.")
        if find_matches(text, SLEEP):
            add("Durante unos días intenta mantener una hora parecida para acostarte y levantarte. Antes de dormir, deja preparada la mochila o las tareas del día siguiente para reducir pendientes en la cabeza.")
            add("Si los problemas para dormir continúan o afectan tus actividades, coméntalo con una persona adulta de confianza para buscar orientación.")
        if find_matches(text, LONELY):
            add("Piensa en una persona concreta con quien te sientas relativamente cómodo y prueba iniciar contacto con algo sencillo, como preguntarle cómo está o proponer una actividad breve.")
            add("Si te están excluyendo o esto ocurre repetidamente, anota ejemplos concretos y coméntalos con una persona adulta de confianza; no tienes que manejarlo sin apoyo.")
        if find_matches(text, BULLYING):
            add("Si hay acoso o amenazas, cuéntaselo a una persona adulta de confianza y solicita apoyo en la escuela.")
        if find_matches(text, FAMILY):
            add("Si hay tensión familiar, busca a una persona adulta segura que no esté involucrada en el conflicto.")
        if find_matches(text, ANGER):
            add("Si estás muy enojado, espera a estar más tranquilo antes de abordar una conversación difícil. Luego intenta explicar qué ocurrió y qué necesitas.")
        if stress_hits:
            add("Haz una lista breve de pendientes y marca cuál tiene una consecuencia más próxima. Trabaja primero en esa tarea durante un periodo corto y deja lo demás para después.")
            add("Si hay demasiadas responsabilidades, habla con quien corresponda para explicar qué puedes terminar y qué plazo o ayuda necesitas; no prometas hacer todo de inmediato.")
        # Las recomendaciones se generan por señales del texto, no por la categoría.
        if positive_hits:
            add("Identifica qué ocurrió y qué contribuyó a que te sintieras bien; conserva aquello que puedas repetir.")
        if "tristeza" in emotions and ("miedo o inseguridad" in emotions or "enojo o frustración" in emotions):
            add("Parece que reconoces varias emociones distintas. En lugar de juzgarlas como buenas o malas, intenta nombrar qué ocurrió antes de cada una y qué necesitabas en ese momento.")
            add("Cuando una emoción sea intensa, haz una pausa antes de responder. Después puedes explicar lo que sientes usando frases como: «me sentí ___ cuando ocurrió ___ y necesito ___», sin culpar ni lastimar a nadie.")
        if "enojo o frustración" in emotions:
            add("Si algo te parece injusto, identifica el hecho concreto y qué cambio pedirías. Explica tu punto cuando estés más tranquilo y escucha también la otra versión.")
        if "miedo o inseguridad" in emotions:
            add("Cuando algo te preocupe, distingue si hay algo que puedas resolver ahora o si necesitas más información. Si no depende de ti todavía, acuerda cuándo volverás a revisarlo.")
        if "tristeza" in emotions and positive_hits:
            add("Reconoce también qué personas, lugares o actividades te hacen sentir acompañado y seguro; pueden ser recursos a los que recurras cuando tengas un día difícil.")
        if "tristeza" in emotions:
            add("Elige una actividad sencilla para hoy, como escuchar música, dibujar o pasar un rato en un espacio común. No tienes que forzarte a cambiar de ánimo inmediatamente.")
        if "miedo o inseguridad" in emotions:
            add("Anota qué sabes con certeza, qué temes que pueda pasar y qué paso concreto te ayudaría a prepararte.")
        if "preocupación" in emotions and not anxiety_hits:
            add("Escribe la preocupación principal y elige qué puedes hacer hoy. Si todavía no depende de ti, decide cuándo volverás a revisarla.")
        if "agotamiento" in emotions:
            add("Si puedes, aplaza una tarea no urgente y toma un descanso. Si el cansancio continúa o afecta tus actividades, coméntalo con una persona adulta de confianza.")
        if "alegría o tranquilidad" in emotions and positive_hits:
            add("Reconoce qué salió bien y qué condiciones ayudaron para identificar lo que te gustaría mantener.")
        if not recommendations:
            if situations:
                add("El texto menciona " + ", ".join(situations[:2]) + ". Identifica qué parte necesitas resolver primero y qué resultado te gustaría conseguir.")
            elif emotions:
                add("Has expresado " + ", ".join(emotions[:2]) + ". Piensa si ahora necesitas descansar, aclarar una duda, resolver algo pendiente o pedir apoyo.")
            else:
                add("Añade qué ocurrió, qué parte te preocupa y qué te gustaría que cambiara para recibir una recomendación más concreta.")

    return {
        "category": category, "signals": signals, "recommendations": recommendations[:6],
        "urgent": bool(urgent_hits), "positive_hits": positive_hits, "negative_hits": negative_hits,
        "emotions": emotions, "situations": situations, "empathetic_reading": empathetic_reading,
        "mixed_emotions": mixed_emotions,
    }

class AlertaMenteApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(f"{APP_NAME} - Herramienta educativa")
        self.root.geometry("1020x760")
        self.root.minsize(780, 620)
        self.root.configure(bg="#eef3f8")
        self.data_path = Path(__file__).resolve().with_name("alerta_mente_datos.json")
        self.data = self.load_data()
        self.build_ui()

    def load_data(self):
        if self.data_path.exists():
            try:
                data = json.loads(self.data_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data.setdefault("history", [])
                    data.setdefault("password_salt", "")
                    data.setdefault("password_hash", "")
                    return data
            except (OSError, json.JSONDecodeError):
                pass
        salt = secrets.token_hex(16)
        return {
            "history": [],
            "password_salt": salt,
            "password_hash": self.hash_password(INITIAL_PASSWORD, salt),
        }

    @staticmethod
    def hash_password(password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 180000).hex()

    def save_data(self):
        try:
            self.data_path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("Error al guardar", f"No se pudieron guardar los datos locales:\n{exc}")

    def verify_password(self, password: str) -> bool:
        expected = self.data.get("password_hash", "")
        salt = self.data.get("password_salt", "")
        return bool(expected and salt and secrets.compare_digest(self.hash_password(password, salt), expected))

    def build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TButton", font=("Segoe UI", 10), padding=8)
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=9)
        style.configure("TLabel", background="#eef3f8", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground="#17365d")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#496078")
        style.configure("Card.TLabelframe", background="white", padding=14)
        style.configure("Card.TLabelframe.Label", background="white", font=("Segoe UI", 11, "bold"), foreground="#17365d")

        header = tk.Frame(self.root, bg="#17365d", padx=22, pady=18)
        header.pack(fill="x")
        tk.Label(header, text="💙  ALERTA-MENTE", bg="#17365d", fg="white",
                 font=("Segoe UI", 23, "bold")).pack(anchor="w")
        tk.Label(header, text="Análisis lingüístico y reflexión sobre bienestar emocional",
                 bg="#17365d", fg="#dbeafe", font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

        notice = tk.Label(
            self.root,
            text="Herramienta educativa, no diagnostica ni sustituye una evaluación profesional. "
                 "Evita escribir nombres, teléfonos, direcciones u otros datos personales. "
                 "Los registros del historial se guardan localmente en este equipo.",
            bg="#fff7df", fg="#654d12", justify="left", wraplength=950,
            padx=14, pady=10, font=("Segoe UI", 9)
        )
        notice.pack(fill="x", padx=18, pady=12)

        content = tk.Frame(self.root, bg="#eef3f8", padx=18)
        content.pack(fill="both", expand=True)
        tk.Label(content, text="ANÁLISIS DE TEXTO", bg="#eef3f8", fg="#17365d",
                 font=("Segoe UI", 13, "bold")).pack(anchor="w")
        tk.Label(content, text="Describe una situación y cómo te hizo sentir. También puedes usar un ejemplo ficticio.",
                 bg="#eef3f8", fg="#496078", font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 8))

        input_frame = tk.Frame(content, bg="white", padx=10, pady=10,
                               highlightthickness=1, highlightbackground="#cbd5e1")
        input_frame.pack(fill="x")
        self.input = tk.Text(input_frame, height=6, wrap="word", font=("Segoe UI", 11),
                             relief="flat", undo=True, maxundo=30)
        self.input.pack(fill="x")
        self.input.bind("<KeyRelease>", self.update_counter)
        self.counter = tk.Label(input_frame, text="0 / 5000", bg="white", fg="#64748b",
                                font=("Segoe UI", 9))
        self.counter.pack(anchor="e", pady=(4, 0))

        actions = tk.Frame(content, bg="#eef3f8")
        actions.pack(fill="x", pady=10)
        ttk.Button(actions, text="🔎 Analizar texto", style="Primary.TButton",
                   command=self.run_analysis).pack(side="left")
        ttk.Button(actions, text="Limpiar", command=self.clear).pack(side="left", padx=7)
        ttk.Button(actions, text="Historial local", command=self.show_history).pack(side="right")
        ttk.Button(actions, text="Borrar historial", command=self.delete_history).pack(side="right", padx=7)
        ttk.Button(actions, text="Cambiar contraseña", command=self.change_password).pack(side="right")

        result_frame = ttk.LabelFrame(content, text="RESULTADO", style="Card.TLabelframe")
        result_frame.pack(fill="both", expand=True, pady=(4, 8))
        self.result = tk.Text(result_frame, wrap="word", height=14, font=("Segoe UI", 10),
                              relief="flat", bg="white", padx=8, pady=8, state="disabled")
        self.result.pack(fill="both", expand=True)
        self.result.tag_configure("heading", font=("Segoe UI", 11, "bold"), foreground="#17365d", spacing1=8)
        self.result.tag_configure("warning", foreground="#9b1c1c", font=("Segoe UI", 10, "bold"))
        self.result.tag_configure("normal", foreground="#243447")

        footer = tk.Label(self.root, text=f"Versión {VERSION} · Procesamiento local · Sin conexión a servidores",
                          bg="#eef3f8", fg="#64748b", font=("Segoe UI", 8))
        footer.pack(pady=(0, 8))

    def update_counter(self, _event=None):
        count = len(self.input.get("1.0", "end-1c"))
        self.counter.config(text=f"{count} / {MAX_TEXT}")
        if count > MAX_TEXT:
            self.input.delete(f"1.0+{MAX_TEXT}c", "end")

    def write_result(self, sections):
        self.result.config(state="normal")
        self.result.delete("1.0", "end")
        for heading, lines, tag in sections:
            self.result.insert("end", heading + "\n", "heading")
            for line in lines:
                self.result.insert("end", "• " + line + "\n", tag)
            self.result.insert("end", "\n")
        self.result.config(state="disabled")

    def run_analysis(self):
        text = self.input.get("1.0", "end-1c").strip()
        if not text:
            messagebox.showinfo("Falta texto", "Escribe una descripción antes de analizar.")
            return
        if len(text) > MAX_TEXT:
            messagebox.showwarning("Texto demasiado largo", f"El límite es de {MAX_TEXT} caracteres.")
            return

        result = analyze(text)
        category = result["category"]
        synthesis = result["empathetic_reading"]

        mood = result["positive_hits"] + result["negative_hits"] + find_matches(text, DEPRESSION)
        anxiety = find_matches(text, ANXIETY)
        priority = find_matches(text, URGENT)
        contextual = result["signals"]
        personal_context = []
        for label, phrases in (
            ("Relaciones personales", RELATIONSHIP), ("Escuela", SCHOOL),
            ("Familia", FAMILY), ("Sueño", SLEEP), ("Acoso o intimidación", BULLYING),
            ("Soledad", LONELY), ("Situaciones de caída o golpe", FALL),
        ):
            if find_matches(text, phrases):
                personal_context.append(label)

        # Se conserva el orden de apartados de la versión web. Los modelos
        # estadísticos se indican como no disponibles: esta edición nativa
        # usa reglas lingüísticas y no debe inventar predicciones.
        sections = [
            ("CATEGORÍA PRINCIPAL", [category], "warning" if category == "MALESTAR" else "normal"),
            ("RECOMENDACIONES", result["recommendations"], "normal"),
            ("ALCANCE Y APOYO", [
                "El programa identifica patrones de palabras y frases mediante reglas sencillas; no comprende toda la situación ni realiza diagnósticos.",
                "No debe utilizarse para vigilar, etiquetar o tomar decisiones sobre otras personas. Si algo te preocupa, busca apoyo de una persona adulta de confianza.",
            ], "normal"),
            ("LÍNEA DE LA VIDA", [
                "En México: 800 911 2000. Servicio de orientación y apoyo emocional.",
                "Si hay una emergencia o peligro inmediato, llama al 911 o pide ayuda a una persona adulta de confianza.",
            ], "warning"),
            ("SÍNTESIS INTERPRETATIVA", [synthesis], "normal"),
            ("EMOCIONES IDENTIFICADAS", result["emotions"] or ["No se identifica una emoción explícita con suficiente claridad."], "normal"),
            ("SITUACIONES MENCIONADAS", result["situations"] or ["No se identifica una situación específica."], "normal"),
            ("INDICADORES DE ÁNIMO", mood or ["Sin coincidencias claras."], "normal"),
            ("INDICADORES DE ANSIEDAD", anxiety or ["Sin coincidencias claras."], "normal"),
            ("SEÑALES CONTEXTUALES", contextual or ["Sin coincidencias claras."], "normal"),
            ("SEÑALES PRIORITARIAS", priority or ["No se detectaron expresiones prioritarias."],
             "warning" if priority else "normal"),
            ("CONTEXTO PERSONAL", personal_context or ["No se identificó un contexto específico."], "normal"),
            ("REGRESIÓN LOGÍSTICA", [
                "No disponible en esta versión nativa de Python; la clasificación se realiza mediante reglas lingüísticas."
            ], "normal"),
            ("TÉRMINOS CON MAYOR APORTE · REGRESIÓN LOGÍSTICA", [
                "No disponible: no se ha integrado ni entrenado ese modelo en esta versión."
            ], "normal"),
            ("NAIVE BAYES", [
                "No disponible en esta versión nativa de Python; no se genera una predicción estadística ficticia."
            ], "normal"),
            ("TÉRMINOS CON MAYOR APORTE · NAIVE BAYES", [
                "No disponible: no se ha integrado ni entrenado ese modelo en esta versión."
            ], "normal"),
        ]
        self.write_result(sections)
        self.data.setdefault("history", []).insert(0, {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "text": text,
            "category": category,
        })
        self.data["history"] = self.data["history"][:100]
        self.save_data()

    def clear(self):
        self.input.delete("1.0", "end")
        self.counter.config(text="0 / 5000")
        self.write_result([])

    def ask_password(self, title: str) -> bool:
        password = simpledialog.askstring(title, "Escribe la contraseña:", show="*", parent=self.root)
        if password is None:
            return False
        if not self.verify_password(password):
            messagebox.showerror("Contraseña incorrecta", "La contraseña no coincide.")
            return False
        return True

    def show_history(self):
        if not self.ask_password("Proteger historial"):
            return
        window = tk.Toplevel(self.root)
        window.title("Historial local")
        window.geometry("800x520")
        window.transient(self.root)
        tk.Label(window, text="HISTORIAL DE ANÁLISIS", font=("Segoe UI", 13, "bold"),
                 fg="#17365d").pack(anchor="w", padx=14, pady=12)
        listing = tk.Listbox(window, font=("Segoe UI", 10), activestyle="dotbox")
        listing.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        history = self.data.get("history", [])
        for item in history:
            preview = item.get("text", "").replace("\n", " ")[:85]
            listing.insert("end", f'{item.get("date", "")} | {item.get("category", "")} | {preview}')
        if not history:
            listing.insert("end", "Todavía no hay análisis guardados.")
        tk.Label(window, text="El historial se almacena en alerta_mente_datos.json junto a este programa.",
                 fg="#64748b").pack(anchor="w", padx=14, pady=(0, 12))

    def delete_history(self):
        if not self.ask_password("Borrar historial"):
            return
        if messagebox.askyesno("Confirmar", "¿Quieres borrar todos los registros del historial local?"):
            self.data["history"] = []
            self.save_data()
            messagebox.showinfo("Historial borrado", "Se borraron los registros guardados.")

    def change_password(self):
        if not self.ask_password("Cambiar contraseña"):
            return
        new_password = simpledialog.askstring("Nueva contraseña", "Escribe una contraseña nueva (mínimo 8 caracteres):",
                                              show="*", parent=self.root)
        if new_password is None:
            return
        if len(new_password) < 8:
            messagebox.showerror("Contraseña no válida", "Debe tener al menos 8 caracteres.")
            return
        confirm = simpledialog.askstring("Confirmar contraseña", "Vuelve a escribir la contraseña:",
                                         show="*", parent=self.root)
        if confirm != new_password:
            messagebox.showerror("No coincide", "Las contraseñas no coinciden.")
            return
        salt = secrets.token_hex(16)
        self.data["password_salt"] = salt
        self.data["password_hash"] = self.hash_password(new_password, salt)
        self.save_data()
        messagebox.showinfo("Contraseña cambiada", "La contraseña se actualizó en este equipo.")


def main():
    root = tk.Tk()
    AlertaMenteApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
