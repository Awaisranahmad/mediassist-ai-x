"""Groq client for MediAssist — the only place that talks to the AI.

Day 2 (2026-12-06): skeleton. The API key comes from Streamlit secrets
or the GROQ_API_KEY environment variable, never from code. If a model
is retired, ask_text() retries once with the fallback model instead of
crashing, so one retirement cannot break the whole app again.
"""

import base64
import os

from src import config


def get_api_key():
    """Return the Groq API key, or None if no key is configured.

    Order: Streamlit secrets first, then the environment variable.
    A missing secrets file must not crash the app.
    """
    try:
        import streamlit as st

        key = st.secrets.get("GROQ_API_KEY")
        if key:
            return key
    except Exception:
        # No secrets file, or Streamlit is not running — fall through.
        pass
    return os.environ.get("GROQ_API_KEY") or None


def get_client():
    """Build a Groq client, or None when no key is configured."""
    key = get_api_key()
    if not key:
        return None
    from groq import Groq

    return Groq(api_key=key)


def _is_model_error(error):
    """True when the API says the model is gone (retired / not found)."""
    text = str(error).lower()
    return "model_not_found" in text or "model_decommissioned" in text


def ask_text(client, messages):
    """Ask the text model; on a retired-model error retry once with fallback.

    `messages` is a list of {"role": ..., "content": ...} dicts.
    Returns the reply text.
    """
    try:
        reply = client.chat.completions.create(
            model=config.TEXT_MODEL, messages=messages
        )
        return reply.choices[0].message.content
    except Exception as error:
        if _is_model_error(error) and config.TEXT_MODEL_FALLBACK:
            reply = client.chat.completions.create(
                model=config.TEXT_MODEL_FALLBACK, messages=messages
            )
            return reply.choices[0].message.content
        raise


def ask_vision(client, prompt, image_bytes, mime_type="image/jpeg"):
    """Ask the vision model about one photo.

    `image_bytes` is the raw photo; it is sent as base64, never saved.
    Returns the reply text.
    """
    encoded = base64.b64encode(image_bytes).decode("utf-8")
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{encoded}"
                    },
                },
            ],
        }
    ]
    reply = client.chat.completions.create(
        model=config.VISION_MODEL, messages=messages
    )
    return reply.choices[0].message.content
