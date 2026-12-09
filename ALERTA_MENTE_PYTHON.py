# -*- coding: utf-8 -*-
"""
ALERTA-MENTE - Aplicacion de escritorio nativa en Python.
No utiliza HTML, JavaScript, Electron, navegador ni paquetes externos.
Requiere Python 3 con Tkinter (incluido normalmente en Windows).
Ejecutar: python ALERTA_MENTE_PYTHON.py
"""
from __future__ import annotations

import hashlib
import os
import threading
import urllib.request
import urllib.error
import json
import re
import secrets
import unicodedata
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

APP_NAME = "ALERTA-MENTE"
VERSION = "3.2.2"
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
    "me siento triste", "me he sentido triste", "estoy triste", "me siento deprimido", "me siento deprimida",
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
    "estoy estresado", "estoy estresada", "me siento estresado", "me siento estresada",
    "ultimamente me siento estresado", "ultimamente me siento estresada",
    "ando estresado", "ando estresada", "me genera estres", "me causa estres",
    "mucha presion", "todo se me viene encima",
    "tengo demasiadas responsabilidades", "no puedo con todo", "me siento al limite",
    "me cuesta concentrarme", "no puedo organizarme", "me siento agotado",
    "estoy preocupado por reprobar", "estoy preocupada por reprobar",
    "me preocupa reprobar", "tengo miedo de reprobar", "temo reprobar",
    "me preocupa perder mis materias", "estoy preocupado por mis materias",
    "estoy preocupada por mis materias", "me angustia reprobar",
]
RELATIONSHIP = [
    "termine con mi novio", "termine con mi novia", "termine mi relacion",
    "termine una relacion", "termine una relacion importante", "ruptura sentimental",
    "me dejo mi novio", "me dejo mi novia", "discuti con mi pareja",
    "problemas con mi pareja", "me siento rechazado", "me siento rechazada",
]
SCHOOL = [
    "me cuesta estudiar", "no entiendo la tarea", "tengo muchas tareas",
    "me va mal en la escuela", "presion academica",
    "proyecto escolar", "proyecto de la escuela", "proyecto para la materia",
    "si no hago bien repruebo", "si no lo hago bien repruebo",
    "si no entrego repruebo", "reprobar la materia", "repruebo la materia",
    "reprobar mis materias", "reprobar una materia", "reprobar materias",
    "perder mis materias", "me preocupa reprobar", "temo reprobar",
]
SLEEP = ["no puedo dormir", "me cuesta dormir", "duermo mal", "tengo insomnio", "pesadillas"]
ANGER = [
    "estoy enojado", "estoy enojada", "tengo mucho coraje", "estoy furioso", "estoy furiosa",
    "me hicieron enojar", "me hizo enojar", "me frustra", "me frustra no poder",
    "me frustra que", "me da coraje", "me molesta que", "estoy harto", "estoy harta",
    "me siento frustrado", "me siento frustrada", "siento frustracion",
    "estoy frustrado", "estoy frustrada", "estoy muy frustrado", "estoy muy frustrada",
    "estoy perdiendo la paciencia", "pierdo la paciencia", "me cuesta mantener la paciencia",
    "me hizo sentir frustrado", "me hizo sentir frustrada", "eso me hizo sentir frustrado", "eso me hizo sentir frustrada",
    "me senti frustrado", "me senti frustrada", "siento enojo", "siento enfado", "enojo cuando", "me enojo cuando",
    "estoy decepcionado", "estoy decepcionada", "me siento decepcionado", "me siento decepcionada",
    "me duele que", "me duele cuando", "me siento ignorado", "me siento ignorada",
    "no me escuchan", "no me toman en cuenta", "me siento incomprendido", "me siento incomprendida",
]
EDUCATION_CONTEXT = [
    "mis alumnos", "mis estudiantes", "los alumnos", "los estudiantes",
    "calificaciones", "reprobar", "oportunidad de pasar", "equipos", "aprendan",
    "atender tiempos", "entregar trabajos", "responsabilidad en clase",
    "proyecto escolar", "proyecto de la escuela", "proyecto para la materia",
    "proyecto", "materia",
]
LONELY = ["me siento solo", "me siento sola", "nadie me entiende", "no tengo amigos", "me excluyen"]
BULLYING = ["me hacen bullying", "sufro bullying", "me acosan", "se burlan de mi", "me amenazan"]
FAMILY = ["problemas en casa", "mis padres discuten", "violencia familiar", "tengo problemas con mi familia"]
FALL = ["me cai de las escaleras", "me cai", "me he caido", "me golpee", "me resbale"]


def generate_ai_guidance(user_text: str, local_result: dict) -> dict:
    """Genera orientación con Ollama en este mismo equipo; no usa servicios en la nube."""
    schema = {
        "type": "object",
        "properties": {
            "sintesis": {"type": "string"},
            "recomendaciones": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "required": ["sintesis", "recomendaciones"],
        "additionalProperties": False
    }

    prompt_data = {
        "texto_usuario": user_text,
        "situaciones_detectadas": local_result.get("situations", []),
        "emociones_detectadas": local_result.get("emotions", []),
        "categoria_orientativa": local_result.get("category"),
        "recomendaciones_de_respaldo": local_result.get("recommendations", []),
    }

    system_prompt = (
        "Eres un asistente educativo de orientación emocional no clínico. "
        "Responde únicamente en español natural, claro y respetuoso. "
        "Lee el texto completo y basa todo exclusivamente en lo que la persona escribió. "
        "Reconoce expresiones directas como 'me siento estresado' o 'me siento estresada' como estrés explícito. "
        "Si menciona un proyecto escolar, una materia o el riesgo de reprobar, reconoce la dificultad escolar y no la niegues. "
        "No inventes escuela, trabajo, familia, síntomas ni acontecimientos. "
        "Distingue una ruptura de pareja de una dificultad escolar. "
        "Si no hay suficiente información, dilo con prudencia. "
        "No diagnostiques ni afirmes ser psicólogo. "
        "Redacta una síntesis breve y de 3 a 5 recomendaciones concretas, "
        "realistas y relacionadas con el texto. Evita frases genéricas. "
        "No incluyas detalles gráficos ni instrucciones dañinas. "
        "Si el texto indica peligro inmediato, recomienda acudir ahora a una persona "
        "adulta de confianza y solicitar ayuda de emergencia. "
        "La respuesta debe respetar exactamente el esquema JSON solicitado: "
        "sintesis como texto y recomendaciones como lista de textos."
    )

    def ask_ollama(messages):
        payload = {
            "model": "qwen2.5:0.5b",
            "stream": False,
            "format": schema,
            "options": {"temperature": 0.1, "num_predict": 350},
            "messages": messages,
        }
        request = urllib.request.Request(
            "http://127.0.0.1:11434/api/chat",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            raise RuntimeError("Ollama respondió con un error: " + detail) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise RuntimeError(
                "No se pudo conectar con Ollama en 127.0.0.1:11434. "
                "Comprueba que Ollama esté abierto."
            ) from exc

        content = data.get("message", {}).get("content", "")
        if not content:
            raise RuntimeError("Ollama respondió, pero no devolvió contenido.")
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError:
            parsed = None
        return content, parsed

    def extract_fields(parsed):
        if not isinstance(parsed, dict):
            return None
        synthesis = (
            parsed.get("sintesis") or parsed.get("síntesis") or
            parsed.get("resumen") or parsed.get("interpretacion") or
            parsed.get("interpretación") or parsed.get("synthesis")
        )
        recommendations = (
            parsed.get("recomendaciones") or parsed.get("recomendación") or
            parsed.get("recommendations") or parsed.get("sugerencias")
        )
        if isinstance(recommendations, str):
            recommendations = [recommendations]
        if not isinstance(synthesis, str) or not isinstance(recommendations, list):
            return None
        cleaned = [str(item).strip() for item in recommendations if str(item).strip()]
        synthesis = synthesis.strip()
        if not synthesis or not cleaned:
            return None
        return {"sintesis": synthesis, "recommendations": cleaned[:5]}

    messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "Analiza este texto. Devuelve solo el JSON solicitado y no cambies "
                "los nombres de las claves:\n" +
                json.dumps(prompt_data, ensure_ascii=False)
            ),
        },
    ]
    output, parsed = ask_ollama(messages)
    result = extract_fields(parsed)
    if result:
        return result

    # Segundo intento: algunos modelos pequeños cambian los nombres de las claves.
    repair_messages = [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": (
                "La respuesta anterior no respetó el formato. Rehazla desde cero "
                "usando el texto original. Es obligatorio devolver exactamente las "
                "claves sintesis y recomendaciones. Texto original:\n" +
                json.dumps(prompt_data, ensure_ascii=False) +
                "\nRespuesta anterior que debes corregir:\n" + output[:1800]
            ),
        },
    ]
    repaired_output, repaired_parsed = ask_ollama(repair_messages)
    result = extract_fields(repaired_parsed)
    if result:
        return result

    raise RuntimeError(
        "Ollama está conectado, pero el modelo no respetó el formato de respuesta "
        "incluso después de un segundo intento. Se conservará el análisis local."
    )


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
    # Detección directa de conflictos laborales: no depende de que una frase emocional
    # concreta aparezca en una lista de palabras clave.
    workplace_phrases = [
        "en mi trabajo", "en el trabajo", "en mi empleo", "en la oficina",
        "compañeros de trabajo", "compañeros del trabajo", "compañeros de oficina",
        "no tienen compromiso con sus responsabilidades", "no cumplen con sus responsabilidades",
        "terminar las actividades que les corresponden", "cargar con todo el trabajo",
        "los demás se despreocupan", "los demas se despreocupan",
        "me cuesta mantener una buena actitud en la oficina",
        "nadie reconoce mi esfuerzo", "nadie reconozca el esfuerzo",
        "no reconocen mi trabajo", "no valoran mi trabajo",
    ]
    workplace_context = any(normalize(phrase) in n for phrase in workplace_phrases)
    workplace_emotional_signals = [
        "me molesta", "me molesta mucho", "me frustra", "me siento frustrado",
        "me siento frustrada", "estoy frustrado", "estoy frustrada",
        "poco valorado", "poco valorada", "no me valoran", "no reconocen mi esfuerzo",
        "menos motivacion", "perdiendo la motivacion", "sin motivacion",
        "me cuesta mantener una buena actitud", "estoy perdiendo la paciencia",
        "me siento ignorado", "me siento ignorada", "me siento desanimado",
        "me siento desanimada",
    ]
    workplace_distress = workplace_context and (
        bool(anger_hits) or any(normalize(p) in n for p in workplace_emotional_signals)
    )
    family_context = any(normalize(p) in n for p in [
        "mi familia no toma en cuenta", "no toman en cuenta lo que pienso",
        "no toman en cuenta lo que siento", "terminamos discutiendo",
        "todo lo que digo esta mal", "prefiero quedarme callada",
        "prefiero quedarme callado", "no pueden escucharme sin juzgarme",
        "no me escuchan sin juzgarme", "acumule muchas cosas", "acumulo muchas cosas"
    ])
    # Admite intensificadores entre el verbo y la emoción: "me siento muy decepcionada",
    # "estoy bastante dolida", etc. Evita depender de una coincidencia literal exacta.
    family_emotion = any(term in n for term in [
        'decepcionad', 'dolid', 'ignorad', 'herid'
    ]) or 'me duele' in n
    family_distress = family_context and (bool(anger_hits) or family_emotion)

    emotion_groups = {
        "tristeza": ["estoy triste", "me siento triste", "me he sentido triste", "me he sentido triste porque", "me siento desanimado", "me siento desanimada", "estoy llorando", "siento tristeza", "siento mucha tristeza", "me da tristeza", "me pone triste", "tristeza cuando algo sale mal"],
        "miedo o inseguridad": ["tengo miedo", "estoy asustado", "estoy asustada", "me siento inseguro", "me siento insegura", "tengo miedo de reprobar", "temo reprobar", "siento miedo", "siento miedo cuando", "miedo cuando me preocupa", "me da miedo"],
        "preocupación": ["estoy preocupado", "estoy preocupada", "me preocupa reprobar", "estoy preocupado por reprobar", "estoy preocupada por reprobar", "me angustia reprobar"],
        "enojo o frustración": ANGER + ["siento enojo", "enojo cuando", "me enojo cuando", "me molesta cuando", "siento enfado"],
        "decepción o dolor emocional": ["me siento decepcionada", "me siento muy decepcionada", "me siento decepcionado", "me siento muy decepcionado", "estoy decepcionada", "estoy muy decepcionada", "estoy decepcionado", "estoy muy decepcionado", "me duele que", "me duele cuando", "me siento ignorada", "me siento ignorado"],
        "soledad": LONELY,
        "estrés o presión": STRESS,
        "agotamiento": ["estoy agotado", "estoy agotada", "no tengo energia", "me siento sin fuerzas", "estoy cansado", "estoy cansada"],
        "preocupación o tristeza por otras personas": ["me siento mal por", "me preocupa que otras personas", "me da tristeza que no puedan", "me siento triste por ellos", "me siento mal por ellos"],
        "alegría o tranquilidad": ["estoy feliz", "me siento feliz", "estoy contento", "estoy contenta", "me siento tranquilo", "me siento tranquila", "me siento en paz", "siento alegria", "siento amor", "siento tranquilidad", "estoy en un lugar seguro"],
    }
    emotions = [label for label, phrases in emotion_groups.items() if find_matches(text, phrases)]

    situation_groups = [
        ("ruptura o conflicto de pareja", RELATIONSHIP),
        ("dificultad escolar", SCHOOL),
        ("problema familiar", FAMILY + ["mi familia no toma en cuenta", "no toman en cuenta lo que pienso", "no toman en cuenta lo que siento", "terminamos discutiendo", "todo lo que digo esta mal", "todo lo que digo está mal", "prefiero quedarme callada", "prefiero quedarme callado", "quedarme callada", "quedarme callado", "no pueden escucharme sin juzgarme", "no me escuchan sin juzgarme", "acumule muchas cosas", "acumulo muchas cosas"]),
        ("acoso o intimidación", BULLYING),
        ("dificultad para dormir", SLEEP),
        ("caída o posible lesión", FALL),
        ("situación de enseñanza y evaluación", EDUCATION_CONTEXT),
        ("preocupación por las limitaciones físicas de personas cercanas", ["no pueden hacer ejercicio", "no pueden hacer trabajos con mucha fuerza", "no pueden hacer esfuerzo físico", "tienen limitaciones físicas", "personas a mi lado", "personas que tengo a mi lado"]),
        ("problema con una compra o reclamación", ["me hizo falta un producto", "me falto un producto", "no venia el producto", "no venia incluido", "producto que compre", "producto que compré", "no hay modo de reclamar", "no puedo reclamar", "no me dejan reclamar", "no me quieren devolver el dinero", "pedido incompleto", "compra incompleta", "me llego incompleto", "me llegó incompleto"]),
        ("conflicto laboral y reparto desigual de responsabilidades", ["compañeros de trabajo", "compañeros del trabajo", "compañeros de oficina", "no tienen compromiso con sus responsabilidades", "no cumplen con sus responsabilidades", "terminar las actividades que les corresponden", "cargar con todo el trabajo", "los demas se despreocupan", "los demás se despreocupan", "me cuesta mantener una buena actitud en la oficina"]),
    ]
    situations = [label for label, phrases in situation_groups if find_matches(text, phrases)]

    normalization_context = has_any(text, ["es normal", "son parte de mi", "son parte de la vida", "no siempre me siento bien", "emociones buenas y malas", "lo importante es no quedarmelas guardadas", "acepto mis emociones"])
    strong_distress = bool(depression_hits or anxiety_hits or stress_hits or urgent_hits)
    mixed_emotions = bool(positive_hits and (negative_hits or anger_hits or has_any(text, ["siento tristeza", "siento miedo", "siento enojo", "tristeza cuando algo sale mal", "miedo cuando algo me preocupa"])))
    explicit_distress = bool(strong_distress or workplace_distress or family_distress or ((negative_hits or anger_hits) and not positive_hits and not normalization_context))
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
    if anger_hits or workplace_distress:
        signals.append("expresiones de enojo o frustración")
    if workplace_context:
        signals.append("conflicto laboral o distribución desigual de responsabilidades")
    if family_context:
        signals.append("conflicto familiar y dificultad para expresar opiniones o sentirse escuchado")
    if education_hits:
        signals.append("contexto de enseñanza, alumnos o evaluación")
    signals.extend("contexto: " + item for item in situations)
    signals.extend("emoción expresada: " + item for item in emotions)

    # Respuesta conversacional: refleja solo lo que aparece en el texto y evita inventar causas.
    if mixed_emotions and normalization_context and not strong_distress:
        empathetic_reading = ("Por lo que cuentas, reconoces que puedes sentir alegría, amor y tranquilidad, "
                              "pero también tristeza, miedo o enojo en algunos momentos. Tiene sentido: "
                              "las emociones cambian según lo que vivimos y sentir una emoción difícil "
                              "no significa automáticamente que haya un problema. También expresas que "
                              "quieres comunicar lo que sientes sin hacer daño; esa es una forma cuidadosa "
                              "de manejarlo.")
    elif mixed_emotions:
        empathetic_reading = ("En tu texto aparecen emociones diferentes. No se contradicen: puedes sentir "
                              "cosas agradables y difíciles a la vez. Para entender mejor la situación, "
                              "importa qué ocurrió, qué tan intenso fue y si esto está afectando tu día a día.")
    elif explicit_distress and situations and emotions:
        empathetic_reading = ("Mencionas " + ", ".join(situations[:2]) + " y expresas " +
                              ", ".join(emotions[:3]) + ". Parece que esa situación te está afectando "
                              "emocionalmente. No quiero asumir más de lo que cuentas: lo importante es "
                              "entender qué parte te está pesando más y qué necesitas ahora.")
    elif explicit_distress and emotions:
        empathetic_reading = ("Por lo que escribes, aparecen " + ", ".join(emotions[:3]) +
                              ". Puede ser una experiencia difícil. No tienes que resolverlo todo de golpe; "
                              "podemos empezar por identificar qué está provocando esa emoción y qué pequeño "
                              "paso te ayudaría en este momento.")
    elif situations and emotions:
        empathetic_reading = ("Mencionas " + ", ".join(situations[:2]) + " y también " +
                              ", ".join(emotions[:3]) + ". Parece que esa situación tiene un significado "
                              "emocional para ti. ¿Qué parte de lo ocurrido te importa o te preocupa más?")
    elif situations:
        empathetic_reading = ("Mencionas " + ", ".join(situations[:3]) +
                              ", pero no queda claro cómo te hizo sentir. No quiero adivinarlo. "
                              "¿Qué fue lo que más te afectó de esa situación?")
    elif positive_hits:
        empathetic_reading = ("Tu texto transmite algo positivo. Vale la pena reconocer qué personas, "
                              "actividades o circunstancias contribuyeron a que te sintieras así.")
    else:
        empathetic_reading = ("Quiero entender mejor lo que cuentas. Por ahora no hay suficiente contexto "
                              "para interpretar cómo te sientes sin hacer suposiciones. Puedes explicar "
                              "qué ocurrió, cómo te hizo sentir y qué te gustaría que cambiara.")

    recommendations = []
    def add(item):
        if item not in recommendations:
            recommendations.append(item)

    balanced_normalized = bool(positive_hits and normalization_context and not strong_distress and not urgent_hits)
    if urgent_hits:
        add("Si esto describe algo que te está pasando, cuéntaselo ahora a una persona adulta de confianza y pídele que se quede contigo.")
        add("Si existe peligro inmediato, llama al 911 en México o pide a una persona cercana que lo haga.")
    elif balanced_normalized:
        add("No necesitas eliminar las emociones desagradables. Cuando aparezcan, intenta ponerles nombre y observar qué situación las despertó.")
        add("Conserva las actividades y relaciones que te aportan tranquilidad, y expresa lo que sientes con respeto cuando necesites hablarlo.")
    else:
        if depression_hits:
            add("Date permiso de reconocer cómo te sientes sin exigirte estar bien de inmediato. Si el desánimo se mantiene, afecta tu rutina o te cuesta disfrutar lo habitual, habla con una persona adulta de confianza y pide orientación de un profesional de salud mental.")
            add("Elige una acción pequeña para hoy —comer algo, ducharte, salir un momento a tomar aire o retomar una actividad sencilla— sin convertirla en una obligación ni esperar que resuelva todo.")
        if anxiety_hits:
            add("Prueba este ejercicio: escribe qué te preocupa, qué hechos conoces y qué parte todavía es una suposición. Después elige una acción pequeña y posible para atender solo lo que está bajo tu control.")
            add("Respira lentamente durante un minuto, sin forzar el ritmo, y dirige tu atención a lo que ves, escuchas y sientes alrededor. Si la preocupación interfiere con tu día con frecuencia, coméntalo con una persona adulta de confianza.")
        if find_matches(text, ["me siento mal por", "me preocupa que no puedan", "no pueden hacer ejercicio", "no pueden hacer trabajos con mucha fuerza", "no pueden hacer esfuerzo físico"]):
            add("Parece que te afecta ver que algunas personas cercanas tienen dificultades para realizar ciertas actividades físicas. Es comprensible que te importe su bienestar; intenta distinguir entre lo que está en tus manos y lo que depende de sus propias condiciones.")
            add("Puedes preguntarles qué tipo de apoyo desean, escuchar cómo viven su situación y ofrecer ayuda sin presionarlas ni asumir que necesitan lo mismo. Respeta sus capacidades y decisiones.")
        if find_matches(text, ["me hizo falta un producto", "me falto un producto", "no venia el producto", "producto que compre", "no hay modo de reclamar", "no puedo reclamar", "no me dejan reclamar", "pedido incompleto", "compra incompleta", "me llego incompleto"]):
            add("Es comprensible que te sientas frustrada o frustrado: esperabas recibir un producto por el que pagaste y ahora no encuentras una forma clara de resolverlo. El problema concreto parece ser la compra incompleta y la falta de un canal de reclamación.")
            add("Revisa el pedido y el comprobante para confirmar qué artículo faltó. Guarda recibos, mensajes y capturas de la compra, y contacta al vendedor o a la plataforma por un canal oficial solicitando por escrito el producto faltante o un reembolso.")
            add("Si no recibes respuesta, consulta las opciones de reclamación de protección al consumidor que correspondan a tu país. Evita compartir datos bancarios o personales en canales no verificados.")
        if workplace_context:
            add("Suena desgastante esforzarte, cumplir y además sentir que tus aportaciones pasan desapercibidas, mientras que tus errores sí reciben atención. Es razonable que eso termine afectando tus ganas de seguir dando el mismo esfuerzo.")
            add("No tienes que demostrar tu valor trabajando cada vez más ni compensar por tu cuenta lo que otras personas dejan pendiente. Durante unos días, lleva un registro sencillo de tus tareas, de lo que terminas y de las actividades extra que tienes que cubrir. Te servirá para explicar el impacto real sin convertir la conversación en un enfrentamiento.")
            add("Cuando tengas un momento tranquilo, plantea dos asuntos por separado: cómo se están repartiendo las tareas y cómo recibes comentarios sobre tu trabajo. Por ejemplo: «Quiero hacer bien mi trabajo, pero últimamente estoy cubriendo pendientes adicionales. También me ayudaría recibir comentarios sobre lo que sí está funcionando, no solamente cuando hay un error. ¿Podemos revisar cómo repartir las tareas y cómo dar seguimiento?»")
            add("Si no cambia después de hablarlo, pide a tu responsable que defina qué tareas tienen prioridad y cuáles pueden esperar cuando la carga sea excesiva. No prometas hacer todo al mismo tiempo. Si la situación ya está afectando tu descanso o tu estado de ánimo fuera del trabajo, coméntalo con alguien de confianza y busca apoyo antes de que el desgaste aumente.")
        if family_context:
            add("Parece que te está doliendo sentir que tu familia no toma en cuenta tu opinión ni tus emociones. También cuentas que callarte para evitar discusiones hace que acumules cosas; es comprensible que eso resulte desgastante.")
            add("Si te parece seguro, elige un momento tranquilo y habla de un solo tema a la vez. Puedes decir: «Cuando intento explicar lo que pienso y terminamos discutiendo, me siento poco escuchada. Necesito que me dejen terminar antes de responder».")
            add("Si hablar cara a cara suele terminar en discusión, escribe primero lo que quieres comunicar o busca a un familiar de confianza que pueda ayudar a que la conversación sea respetuosa. No tienes que resolverlo todo en una sola charla.")
        if relationship_hits and has_any(text, ["termine con mi novio", "termine con mi novia", "termine una relacion", "termine mi relacion", "ruptura sentimental", "me dejo mi novio", "me dejo mi novia"]):
            add("Una ruptura puede remover muchas emociones. No tienes que decidir ahora qué hacer con la relación ni sentirte mejor de inmediato; date tiempo para asimilar lo ocurrido.")
            add("Por ahora, elige una actividad sencilla que te ayude a mantener tu rutina —comer, descansar, caminar un poco o retomar algo que disfrutas— y procura no aislarte de las personas con quienes te sientes seguro.")
            add("Si necesitas hablar con tu expareja, espera a sentirte con más calma y piensa primero qué quieres comunicar. Si la tristeza se mantiene, se intensifica o afecta tus actividades diarias, cuéntaselo a una persona adulta de confianza y pide orientación.")
        elif relationship_hits:
            add("Antes de hablar, aclara para ti qué necesitas: que te escuchen, resolver un desacuerdo o marcar un límite. Cuando sea seguro hacerlo, habla desde tu experiencia: «yo me sentí… cuando… y me gustaría…».")
            add("No tienes que resolver la relación en una sola conversación. Date tiempo para pensar qué trato consideras respetuoso y busca apoyo de alguien confiable si te sientes presionado o inseguro.")
        if anger_hits:
            add("Cuando notes que el enojo aumenta, haz una pausa y evita responder en caliente. Cuando estés más tranquilo, identifica qué límite o necesidad no fue atendido.")
            add("Puedes expresar el desacuerdo describiendo el hecho concreto, cómo te afectó y qué cambio propones, sin insultos, amenazas ni etiquetas.")
        if education_hits:
            add("Separa el problema en partes: qué ocurrió, qué necesitas que cambie y cuál es el siguiente paso realista. Si participan otras personas, acuerden responsabilidades claras y una fecha para revisar cómo va.")
            add("Reconoce el esfuerzo que sí se hizo, sin cargar tú solo con todo. Si la situación te supera, pide apoyo a un docente, orientador o adulto de confianza.")
        if find_matches(text, SCHOOL) and has_any(text, ["proyecto", "materia", "reprobar", "escuela", "tarea"]):
            add("La preocupación parece estar relacionada con un proyecto que puede afectar tu calificación. Revisa las instrucciones o la rúbrica y divide el trabajo en entregables pequeños; empieza por la parte que más puntaje aporta.")
            add("Anota qué necesitas terminar y cuánto tiempo tienes. Si alguna instrucción no está clara, pregunta cuanto antes al docente qué es indispensable para aprobar y si puede revisar un avance antes de la entrega.")
        if find_matches(text, SCHOOL) and has_any(text, ["reprobar", "me preocupa la escuela", "no entiendo", "tareas", "examen", "proyecto", "materia"]):
            add("Anota las tareas o temas pendientes y elige uno para empezar. Si no entiendes algo, prepara una pregunta específica para tu docente.")
        if find_matches(text, SLEEP):
            add("Prueba mantener horarios de descanso parecidos y dejar anotados los pendientes antes de acostarte. Si el problema continúa y afecta tu día, coméntalo con una persona adulta de confianza.")
        if find_matches(text, LONELY):
            add("Piensa en alguien con quien te sientas seguro y empieza con un contacto sencillo. Si te están excluyendo o esto se repite, busca apoyo de una persona adulta.")
        if find_matches(text, BULLYING):
            add("Si hay burlas, amenazas o acoso repetido, no tienes que resolverlo a solas: cuéntaselo a una persona adulta de confianza y pide apoyo en la escuela.")
        if find_matches(text, FALL):
            add("Si la caída ocurrió realmente, avisa a una persona adulta. Si tienes dolor fuerte, mareo, vómitos o dificultad para moverte, busca atención médica.")
        if not recommendations and positive_hits:
            add("Detente un momento a reconocer qué contribuyó a que te sintieras bien. Si puedes, reserva espacio para repetir esa actividad o compartir ese momento con alguien importante.")
        if not recommendations and emotions:
            add("Ponle nombre a la emoción y pregúntate: «¿Qué pasó antes de sentir esto?, ¿qué necesito ahora y qué paso pequeño puedo dar?». No hace falta encontrar una respuesta perfecta.")
        if not recommendations:
            add("Antes de sacar conclusiones, intenta describir qué ocurrió, qué significado tuvo para ti y qué tipo de apoyo o cambio te ayudaría.")
    if not recommendations:
        add("Si quieres, puedes ampliar un poco el contexto para que las sugerencias sean más concretas y no asumir cosas que no has mencionado.")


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
            text="Herramienta educativa: no diagnostica ni sustituye una evaluación profesional. "
                 "La IA funciona mediante Ollama en este equipo; el texto no se envía a servidores externos. "
                 "Evita incluir nombres, teléfonos, direcciones u otros datos identificables. "
                 "El historial permanece guardado localmente.",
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

        footer = tk.Label(self.root, text=f"Versión {VERSION} · IA local mediante Ollama",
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
            ("RECOMENDACIONES PERSONALIZADAS", result["recommendations"], "normal"),
            ("ALCANCE Y APOYO", [
                "El análisis inicial identifica patrones de palabras y frases mediante reglas locales; la interpretación completa puede requerir contexto y no constituye un diagnóstico.",
                "No debe utilizarse para vigilar, etiquetar o tomar decisiones sobre otras personas. Si algo te preocupa, busca apoyo de una persona adulta de confianza.",
            ], "normal"),
            ("LÍNEA DE LA VIDA", [
                "En México: 800 911 2000. Servicio de orientación y apoyo emocional.",
                "Si hay una emergencia o peligro inmediato, llama al 911 o pide ayuda a una persona adulta de confianza.",
            ], "warning"),
            ("RESPUESTA Y SÍNTESIS", [synthesis], "normal"),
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
        self.ai_status = "Generando recomendaciones personalizadas con IA..."
        self.root.title(f"{APP_NAME} - IA en proceso")
        def ai_worker():
            try:
                ai_result = generate_ai_guidance(text, result)
                self.root.after(0, lambda: self.apply_ai_guidance(sections, ai_result))
            except Exception as exc:
                self.root.after(0, lambda error=str(exc): self.show_ai_fallback(error))
        threading.Thread(target=ai_worker, daemon=True).start()
        self.data.setdefault("history", []).insert(0, {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "text": text,
            "category": category,
        })
        self.data["history"] = self.data["history"][:100]
        self.save_data()


    def apply_ai_guidance(self, sections, ai_result):
        updated = []
        for heading, lines, tag in sections:
            if heading == "RECOMENDACIONES PERSONALIZADAS":
                updated.append((heading, ai_result["recommendations"], tag))
            elif heading == "RESPUESTA Y SÍNTESIS":
                updated.append((heading, [ai_result["sintesis"]], tag))
            elif heading == "ALCANCE Y APOYO":
                updated.append((heading, [
                    "Orientación generada por IA a partir del texto compartido. No es un diagnóstico ni sustituye a un profesional.",
                    "El texto se procesó mediante Ollama en este mismo equipo; no se envió a un servicio externo."
                ], tag))
            else:
                updated.append((heading, lines, tag))
        self.write_result(updated)
        self.root.title(f"{APP_NAME} - IA activa")

    def show_ai_fallback(self, error):
        self.root.title(f"{APP_NAME} - modo local")
        messagebox.showwarning(
            "No se pudo generar la orientación con IA",
            error + "\n\nSe muestran los resultados del análisis local basado en reglas. "
            "Si Ollama ya está abierto, el modelo pudo responder con un formato no compatible; "
            "la aplicación conservará el análisis local sin inventar recomendaciones de IA."
        )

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
