"""Explicit owner preference for Ultron's reply language (not microphone STT)."""
from backend.app.memory.persistent_memory import PersistentMemory

_KEY = "ultron_reply_language.v1"
CHOICES = ("auto", "english", "hindi", "hinglish")
DEFAULT = "auto"


def get_reply_language() -> str:
    try:
        value = PersistentMemory().get(_KEY)
    except Exception:
        return DEFAULT
    return value if value in CHOICES else DEFAULT


def set_reply_language(value: str) -> str:
    if value not in CHOICES:
        raise ValueError("Choose auto, english, hindi, or hinglish.")
    PersistentMemory().set(_KEY, value)
    return value


def ultron_language_instruction() -> str:
    """A fixed instruction, never arbitrary preference text or history."""
    instructions = {
        "auto": "Match the owner's current language: English for English, Hindi for Hindi, and natural Hinglish for mixed Hindi-English. Honor a specific language request in the current message.",
        "english": "Reply in English by default; honor a specific language request in the current message.",
        "hindi": "Reply in natural Hindi by default; preserve technical terms where useful and honor a specific language request in the current message.",
        "hinglish": "Reply in natural Hinglish by default, using English technical terms; honor a specific language request in the current message.",
    }
    return "\n\n[ULTRON_REPLY_LANGUAGE]\n" + instructions[get_reply_language()] + "\n[/ULTRON_REPLY_LANGUAGE]"

_STYLE_KEY = "assistant_reply_style.v1"
STYLE_CHOICES = ("natural", "concise", "detailed")


def get_reply_style() -> str:
    try:
        value = PersistentMemory().get(_STYLE_KEY)
    except Exception:
        return "natural"
    return value if value in STYLE_CHOICES else "natural"


def set_reply_style(value: str) -> str:
    if value not in STYLE_CHOICES:
        raise ValueError("Choose natural, concise, or detailed.")
    PersistentMemory().set(_STYLE_KEY, value)
    return value


def reply_style_instruction(input_source: str) -> str:
    """Static style instructions, shared by both personas; not a security boundary."""
    choices = {
        "natural": "Match detail to the question; be natural and direct.",
        "concise": "By default be brief and direct; include important caveats and expand when asked.",
        "detailed": "By default explain useful details and steps; honor a request for a short answer.",
    }
    voice = " For spoken replies prefer short, natural sentences unless detail is requested." if input_source == "voice" else ""
    return "\n\n[REPLY_STYLE]\n" + choices[get_reply_style()] + voice + "\n[/REPLY_STYLE]"
