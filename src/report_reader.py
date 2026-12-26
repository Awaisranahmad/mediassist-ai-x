"""Lab Report Reader — Day 3.

Upload a lab report as a PDF or a photo, read it, and explain the
results in simple words in the language the user picked. PDF text is
extracted locally with pypdf; photos go to the vision model. The AI
is told to explain simply, flag high/low values, and never diagnose
or suggest a dose. No data is stored: the upload is processed and
then discarded, and the filename is never used as a file path.
"""

import os

from src import config, file_types, groq_client

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


def validate_upload(file_bytes, filename):
    """Check one upload. Returns an error string, or None when it is fine.

    Rejects empty files, files over MAX_UPLOAD_MB, and anything that is
    not a PDF or a photo. The caller shows the returned message as-is.
    """
    if not file_bytes:
        return "The file is empty — please upload a report file."
    max_bytes = config.MAX_UPLOAD_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        return (
            f"The file is bigger than {config.MAX_UPLOAD_MB} MB — "
            "please upload a smaller file."
        )
    ext = os.path.splitext(filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return (
            "That file type is not supported — please upload a PDF "
            "or a photo (JPG or PNG)."
        )
    if not file_types.matches_extension(file_bytes, ext):
        return (
            "That file does not look like a real PDF or photo — "
            "please upload the original report file."
        )
    return None


def extract_pdf_text(file_bytes):
    """Return the text of a PDF, or "" when it holds no readable text.

    A scanned-image PDF has no text layer, so it returns "" and the
    caller asks the user to upload the report as a photo instead.
    """
    import io

    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    parts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            parts.append(text)
    return "\n".join(parts)


def build_report_prompt(language_code, report_text):
    """Prompt for the text model: explain this report simply.

    The system prompt is sent as its own message, so it is not
    repeated here.
    """
    language = config.LANGUAGES.get(language_code, "English")
    return (
        f"Explain this lab report in {language}, in simple words a "
        "non-expert can understand. List the main test results, say "
        "which values look high or low and what that usually means, "
        "and keep it short. Do not give a diagnosis and do not suggest "
        "any medicine or dose.\n\n"
        f"Lab report:\n{report_text}"
    )


def build_photo_prompt(language_code):
    """Prompt for the vision model: read a photo of a lab report."""
    language = config.LANGUAGES.get(language_code, "English")
    return (
        f"{config.SYSTEM_PROMPT}\n\n"
        f"Read this photo of a lab report and explain it in {language}, "
        "in simple words a non-expert can understand. List the main test "
        "results, say which values look high or low and what that usually "
        "means, and keep it short. Do not give a diagnosis and do not "
        "suggest any medicine or dose. If you cannot read the report "
        "clearly, say so instead of guessing."
    )


def explain_report(client, language, file_bytes, filename):
    """Explain one lab report. Returns the explanation text.

    PDFs are read as text and explained by the text model; photos are
    explained by the vision model. Raises ValueError with a friendly
    message when the upload is bad, unreadable, or no API key is set.
    """
    if client is None:
        raise ValueError(
            "No Groq API key is set. Add it to .streamlit/secrets.toml "
            "or set the GROQ_API_KEY environment variable."
        )
    error = validate_upload(file_bytes, filename)
    if error:
        raise ValueError(error)
    ext = os.path.splitext(filename or "")[1].lower()
    if ext == ".pdf":
        report_text = extract_pdf_text(file_bytes)
        if not report_text.strip():
            raise ValueError(
                "This PDF has no readable text — it may be a scanned "
                "image. Please upload the report as a photo instead."
            )
        messages = [
            {"role": "system", "content": config.SYSTEM_PROMPT},
            {"role": "user", "content": build_report_prompt(language, report_text)},
        ]
        return groq_client.ask_text(client, messages)
    mime_type = "image/png" if ext == ".png" else "image/jpeg"
    return groq_client.ask_vision(
        client, build_photo_prompt(language), file_bytes, mime_type
    )
