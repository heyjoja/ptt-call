"""Which language a command is in, and the voice and the instruction that go with it (ADR 0067).

A plain word count: a model call to find the language would cost tokens that the answer does not need.
"""

import re

SPANISH = frozenset(
    ["hola", "saluda", "saludo", "dime", "di", "dame", "explica", "resume", "resumen", "cuenta", "cuál", "cual", "qué", "que", "cómo", "como", "quién", "quien", "por", "para", "el", "la", "los", "las", "un", "una", "de", "del", "en", "es", "y", "con", "sin", "mi", "tu", "su", "gracias", "buenos", "buenas", "ayuda", "hora", "día", "dia", "todos", "todas", "equipo", "reunión", "puedes", "podrías", "pon", "quita", "lee", "repite", "cuánto", "cuanto", "dónde", "donde", "cuándo", "cuando"]
)
ENGLISH = frozenset(
    ["hello", "hi", "say", "tell", "give", "explain", "summarize", "summary", "the", "what", "who", "how", "why", "when", "where", "is", "are", "was", "it", "you", "your", "please", "thanks", "thank", "everyone", "everybody", "time", "help", "can", "could", "read", "repeat", "of", "to", "in", "and", "with", "my", "us"]
)
VOICES = {  # Cartesia Sonic 3 voices through LiveKit Inference
    "es": "5c5ad5e7-1020-476b-8b91-fdcbe9cc313c",  # Daniela, calm Mexican female (es-MX)
    "en": "9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",  # Jacqueline, confident American female (en-US)
}
ANSWER_IN = {"es": "Responde en español natural.", "en": "Answer in natural English."}


def spoken(command: str) -> str:
    """'es' or 'en'. What cannot be told apart is Spanish, the main language of the team."""
    text = command.lower()
    words = re.findall(r"[a-záéíóúüñ]+", text)
    spanish = sum(word in SPANISH for word in words) + 2 * bool(re.search(r"[áéíóúñ¿¡]", text))
    english = sum(word in ENGLISH for word in words)
    return "en" if english > spanish else "es"
