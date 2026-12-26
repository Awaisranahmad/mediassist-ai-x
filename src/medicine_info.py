"""Medicine Photo Info — Day 4.

Take a photo of a medicine strip or box, identify the medicine, and
explain what it is used for, the usual dose and the common warnings,
in the language the user picked. The photo goes to the vision model;
nothing is stored. The AI is told never to diagnose, never to
prescribe a dose as if it were medical advice, and to say so instead
of guessing when it cannot read the name on the pack.
"""

import os

from src import config, file_types, groq_client

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def validate_photo(file_bytes, filename):
    """Check one medicine photo. Returns an error string, or None when it is fine.

    Rejects empty files, files over MAX_UPLOAD_MB, and anything that is
    not a JPG or PNG photo. A PDF is not accepted here — a medicine
    photo is a photo, not a document. The caller shows the returned
    message as-is.
    """
    if not file_bytes:
        return "The photo is empty — please take a photo of the medicine."
    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        return (
            f"The photo is bigger than {config.MAX_UPLOAD_MB} MB — "
            "please take a smaller photo."
        )
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            "That file type is not supported — please upload a photo "
            "of the medicine (JPG or PNG)."
        )
    if not file_types.matches_extension(file_bytes, ext):
        return (
            "That file does not look like a real photo — "
            "please upload the original photo of the medicine."
        )
    return None


def build_medicine_prompt(language_code):
    """Prompt for the vision model: identify a medicine from its photo.

    The system prompt is included here because ask_vision() sends a
    single user message with the photo (see build_photo_prompt in
    report_reader.py for the same pattern).
    """
    language = config.LANGUAGES.get(language_code, "English")
    return (
        f"{config.SYSTEM_PROMPT}\n\n"
        f"Look at this photo of a medicine strip or box and explain it "
        f"in {language}, in simple words a non-expert can understand. "
        "Tell the user: the name of the medicine and its strength if you "
        "can read them, what the medicine is usually used for, the usual "
        "dose as general information only, the common warnings and side "
        "effects, and how to store it. Say clearly that the user must "
        "take only the dose their own doctor or pharmacist told them. "
        "Do not give a diagnosis. If you cannot read the name on the "
        "pack clearly, say so instead of guessing."
    )


def identify_medicine(client, language, image_bytes, filename):
    """Identify one medicine from a photo. Returns the explanation text.

    The filename decides the MIME type (PNG as image/png, JPG as
    image/jpeg), mirroring explain_report() in report_reader.py — the
    Day 2 stub took a mime_type argument instead, which is replaced
    by this simpler call. Raises ValueError with a friendly message
    when the upload is bad or no API key is set.
    """
    if client is None:
        raise ValueError(
            "No Groq API key is set. Add it to .streamlit/secrets.toml "
            "or set the GROQ_API_KEY environment variable."
        )
    error = validate_photo(image_bytes, filename)
    if error:
        raise ValueError(error)
    ext = os.path.splitext(filename or "")[1].lower()
    mime_type = "image/png" if ext == ".png" else "image/jpeg"
    return groq_client.ask_vision(
        client, build_medicine_prompt(language), image_bytes, mime_type
    )
