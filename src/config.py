"""MediAssist configuration — one place for every setting.

Day 2 (2026-12-06): app skeleton. Models use Groq's live models only:
text is openai/gpt-oss-120b with openai/gpt-oss-20b as fallback (the old
Llama models were retired by Groq, so they are not used anywhere here);
vision is qwen/qwen3.8-27b, the only vision-capable model Groq lists.
If a model is retired later, change it here and nowhere else.
"""

# Languages the app can answer in: code -> display name.
# Awais asked for every language to be supported; these 10 are Day 1's list.
LANGUAGES = {
    "ur": "Urdu",
    "en": "English",
    "hi": "Hindi",
    "pa": "Punjabi",
    "ar": "Arabic",
    "bn": "Bengali",
    "tr": "Turkish",
    "fr": "French",
    "es": "Spanish",
    "de": "German",
}

DEFAULT_LANGUAGE = "ur"

# Groq models (verified live, December 2026).
TEXT_MODEL = "openai/gpt-oss-120b"
TEXT_MODEL_FALLBACK = "openai/gpt-oss-20b"
VISION_MODEL = "qwen/qwen3.8-27b"

# Uploads bigger than this are rejected before any processing.
MAX_UPLOAD_MB = 10

# Short prompt the AI gets with every request, so answers stay simple.
SYSTEM_PROMPT = (
    "You are MediAssist, a helpful health assistant. Explain in simple "
    "words a non-expert can understand. Never give a diagnosis and never "
    "prescribe a dose as if it were medical advice. Always end by saying "
    "the user should check with a real doctor or pharmacist."
)
