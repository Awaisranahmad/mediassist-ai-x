"""Tests for config + the Groq client (Day 5) — stdlib only.

No key, no network, no installed Streamlit/Groq: the Streamlit stub
lives in test_report_reader.py (Day 3) and is reused here, and `groq`
is stubbed in this file. Day 6 adds CheckConnectionTests for the new
check_connection() helper. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import base64
import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from test_report_reader import calls, fake_streamlit
except ImportError:  # run as tests.test_groq_client from the repo root
    from tests.test_report_reader import calls, fake_streamlit

from src import config, groq_client  # noqa: E402

# ---------------------------------------------------------------------------
# Stub `groq` — get_client() imports Groq lazily, so this only needs to
# exist in sys.modules before get_client() is called.
# ---------------------------------------------------------------------------
fake_groq = types.ModuleType("groq")


class FakeGroq:
    """Records the key it was built with; no network is ever touched."""

    def __init__(self, api_key=None):
        self.api_key = api_key


fake_groq.Groq = FakeGroq
sys.modules["groq"] = fake_groq


class _FakeResponse:
    def __init__(self, text):
        self.choices = [
            types.SimpleNamespace(
                message=types.SimpleNamespace(content=text)
            )
        ]


class _FakeChatClient:
    """Stands in for a Groq client; each create() plays one outcome.

    outcomes: list of ("ok", text) or ("error", message).
    `chat.completions.create(...)` is how the real client is called.
    """

    def __init__(self, outcomes):
        self.calls = []
        self._outcomes = list(outcomes)

    @property
    def chat(self):
        return self

    @property
    def completions(self):
        return self

    def create(self, model, messages):
        self.calls.append((model, messages))
        kind, value = self._outcomes.pop(0)
        if kind == "error":
            raise Exception(value)
        return _FakeResponse(value)


class _FakeModelsClient:
    """Stands in for a Groq client; models.list() plays one outcome.

    outcome: ("ok", ignored) or ("error", message).
    `models.list()` is how the real client lists models.
    """

    def __init__(self, outcome):
        self.outcome = outcome
        self.list_calls = 0

    @property
    def models(self):
        return self

    def list(self):
        self.list_calls += 1
        kind, value = self.outcome
        if kind == "error":
            raise Exception(value)
        return ["openai/gpt-oss-120b"]


class _RaisingSecrets:
    """secrets.get() that blows up, like a missing secrets file."""

    def get(self, *args, **kwargs):
        raise FileNotFoundError("no secrets.toml here")


RETIRED_MODEL_IDS = (
    "llama-3.3-70b-versatile",
    "llama3-70b-8192",
    "llama-3.1-8b-instant",
    "llama-4-scout-17b-16e-instruct",
    "llama-4-maverick-17b-128e-instruct",
)


class ConfigTests(unittest.TestCase):
    def test_ten_languages(self):
        self.assertEqual(len(config.LANGUAGES), 10)
        for code, name in config.LANGUAGES.items():
            self.assertEqual(len(code), 2, code)
            self.assertTrue(name, code)

    def test_default_language_is_one_of_the_ten(self):
        self.assertIn(config.DEFAULT_LANGUAGE, config.LANGUAGES)
        self.assertEqual(config.DEFAULT_LANGUAGE, "ur")

    def test_text_model_has_a_different_fallback(self):
        self.assertTrue(config.TEXT_MODEL)
        self.assertTrue(config.TEXT_MODEL_FALLBACK)
        self.assertNotEqual(config.TEXT_MODEL, config.TEXT_MODEL_FALLBACK)

    def test_vision_model_is_set(self):
        self.assertTrue(config.VISION_MODEL)

    def test_no_retired_model_id_in_config(self):
        # Groq retired every Llama model this app used to name; a
        # retired id in the model constants would break the app.
        live = (
            config.TEXT_MODEL,
            config.TEXT_MODEL_FALLBACK,
            config.VISION_MODEL,
        )
        for retired in RETIRED_MODEL_IDS:
            for model in live:
                self.assertNotEqual(model, retired, retired)

    def test_max_upload_is_a_positive_number(self):
        self.assertIsInstance(config.MAX_UPLOAD_MB, int)
        self.assertGreater(config.MAX_UPLOAD_MB, 0)

    def test_system_prompt_forbids_diagnosis_and_points_to_a_doctor(self):
        self.assertIn("Never give a diagnosis", config.SYSTEM_PROMPT)
        self.assertIn("doctor", config.SYSTEM_PROMPT)


class GetApiKeyTests(unittest.TestCase):
    def test_secrets_key_wins_over_env(self):
        with (
            mock.patch.object(
                fake_streamlit,
                "secrets",
                {"GROQ_API_KEY": "secret-key"},
            ),
            mock.patch.dict(os.environ, {"GROQ_API_KEY": "env-key"}),
        ):
            self.assertEqual(groq_client.get_api_key(), "secret-key")

    def test_env_key_used_when_no_secrets_key(self):
        with (
            mock.patch.object(fake_streamlit, "secrets", {}),
            mock.patch.dict(os.environ, {"GROQ_API_KEY": "env-key"}),
        ):
            self.assertEqual(groq_client.get_api_key(), "env-key")

    def test_empty_secrets_key_falls_back_to_env(self):
        with (
            mock.patch.object(
                fake_streamlit, "secrets", {"GROQ_API_KEY": ""}
            ),
            mock.patch.dict(os.environ, {"GROQ_API_KEY": "env-key"}),
        ):
            self.assertEqual(groq_client.get_api_key(), "env-key")

    def test_none_when_no_key_anywhere(self):
        with mock.patch.object(fake_streamlit, "secrets", {}):
            with mock.patch.dict(os.environ):
                os.environ.pop("GROQ_API_KEY", None)
                self.assertIsNone(groq_client.get_api_key())

    def test_missing_secrets_file_does_not_crash(self):
        # st.secrets.get raising (no secrets.toml) must fall through
        # to the environment variable, not crash the app at startup.
        with (
            mock.patch.object(
                fake_streamlit, "secrets", _RaisingSecrets()
            ),
            mock.patch.dict(os.environ, {"GROQ_API_KEY": "env-key"}),
        ):
            self.assertEqual(groq_client.get_api_key(), "env-key")


class GetClientTests(unittest.TestCase):
    def test_none_when_no_key(self):
        with (
            mock.patch.object(fake_streamlit, "secrets", {}),
            mock.patch.dict(os.environ),
        ):
            os.environ.pop("GROQ_API_KEY", None)
            self.assertIsNone(groq_client.get_client())

    def test_returns_groq_client_with_the_key(self):
        with mock.patch.object(
            groq_client, "get_api_key", return_value="test-key"
        ):
            client = groq_client.get_client()
        self.assertIsInstance(client, FakeGroq)
        self.assertEqual(client.api_key, "test-key")


class CheckConnectionTests(unittest.TestCase):
    def test_ok_when_groq_answers(self):
        client = _FakeModelsClient(("ok", None))
        self.assertIsNone(groq_client.check_connection(client))
        self.assertEqual(client.list_calls, 1)

    def test_none_client_is_a_no_key_message(self):
        result = groq_client.check_connection(None)
        self.assertIn("No Groq API key", result)

    def test_401_means_wrong_or_expired_key(self):
        client = _FakeModelsClient(
            ("error",
             "Error code: 401 - {'error': {'message': 'Invalid API Key'}}")
        )
        result = groq_client.check_connection(client)
        self.assertIn("wrong or expired", result)
        self.assertIn("console.groq.com", result)

    def test_rate_limit_says_wait(self):
        client = _FakeModelsClient(
            ("error", "Error code: 429 - rate_limit_exceeded")
        )
        result = groq_client.check_connection(client)
        self.assertIn("rate limit", result)

    def test_other_errors_mean_unreachable(self):
        client = _FakeModelsClient(("error", "Connection error."))
        result = groq_client.check_connection(client)
        self.assertIn("Could not reach Groq", result)

    def test_no_raw_error_text_leaks(self):
        # The returned message must be one of ours, never the raw error.
        client = _FakeModelsClient(("error", "weird-internal-detail-123"))
        result = groq_client.check_connection(client)
        self.assertNotIn("weird-internal-detail-123", result)


class AskTextTests(unittest.TestCase):
    def test_primary_model_success(self):
        client = _FakeChatClient([("ok", "hello")])
        reply = groq_client.ask_text(
            client, [{"role": "user", "content": "hi"}]
        )
        self.assertEqual(reply, "hello")
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(client.calls[0][0], config.TEXT_MODEL)

    def test_falls_back_on_model_not_found(self):
        client = _FakeChatClient(
            [("error", "model_not_found: that model is gone"), ("ok", "retry")]
        )
        reply = groq_client.ask_text(
            client, [{"role": "user", "content": "hi"}]
        )
        self.assertEqual(reply, "retry")
        self.assertEqual(
            [model for model, _ in client.calls],
            [config.TEXT_MODEL, config.TEXT_MODEL_FALLBACK],
        )

    def test_falls_back_on_model_decommissioned(self):
        client = _FakeChatClient(
            [("error", "model_decommissioned"), ("ok", "retry")]
        )
        reply = groq_client.ask_text(
            client, [{"role": "user", "content": "hi"}]
        )
        self.assertEqual(reply, "retry")
        self.assertEqual(len(client.calls), 2)

    def test_no_retry_on_rate_limit(self):
        client = _FakeChatClient([("error", "rate_limit_exceeded")])
        with self.assertRaisesRegex(Exception, "rate_limit"):
            groq_client.ask_text(client, [{"role": "user", "content": "hi"}])
        self.assertEqual(len(client.calls), 1)

    def test_fallback_failure_raises(self):
        client = _FakeChatClient(
            [
                ("error", "model_not_found: primary is gone"),
                ("error", "model_not_found: fallback is gone too"),
            ]
        )
        with self.assertRaisesRegex(Exception, "model_not_found"):
            groq_client.ask_text(client, [{"role": "user", "content": "hi"}])
        self.assertEqual(len(client.calls), 2)


class AskVisionTests(unittest.TestCase):
    def test_sends_base64_photo_with_mime(self):
        client = _FakeChatClient([("ok", "a white tablet")])
        photo = b"\xff\xd8\xff-fake-jpeg"
        reply = groq_client.ask_vision(
            client, "What is this?", photo, "image/jpeg"
        )
        self.assertEqual(reply, "a white tablet")
        self.assertEqual(len(client.calls), 1)
        model, messages = client.calls[0]
        self.assertEqual(model, config.VISION_MODEL)
        parts = messages[0]["content"]
        self.assertEqual(parts[0]["text"], "What is this?")
        url = parts[1]["image_url"]["url"]
        self.assertTrue(url.startswith("data:image/jpeg;base64,"))
        self.assertEqual(
            base64.b64decode(url.split(",", 1)[1]), photo
        )

    def test_default_mime_is_jpeg(self):
        client = _FakeChatClient([("ok", "seen")])
        groq_client.ask_vision(client, "What is this?", b"photo-bytes")
        url = client.calls[0][1][0]["content"][1]["image_url"]["url"]
        self.assertTrue(url.startswith("data:image/jpeg;base64,"))

    def test_png_mime_is_kept(self):
        client = _FakeChatClient([("ok", "seen")])
        groq_client.ask_vision(
            client, "What is this?", b"png-bytes", "image/png"
        )
        url = client.calls[0][1][0]["content"][1]["image_url"]["url"]
        self.assertTrue(url.startswith("data:image/png;base64,"))


if __name__ == "__main__":
    unittest.main()
