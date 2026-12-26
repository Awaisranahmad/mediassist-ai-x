"""Tests for the Lab Report Reader (Day 3) — stdlib only.

No key, no network, no installed Streamlit/Groq/pypdf: those three
are stubbed in this file. Day 6 adds a sidebar button + error to the
stub (the app's new "Check my key" button) and two smoke tests for it.
Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------------------
# Stub `streamlit` before importing app.py.
# ---------------------------------------------------------------------------
calls = []  # (name, args) for every stubbed Streamlit call, in order.


class _Tab:
    def __enter__(self):
        return None

    def __exit__(self, *exc):
        return False


class _Sidebar:
    def selectbox(self, label, options, format_func=None, index=0):
        calls.append(("sidebar.selectbox", (label,)))
        return options[index]

    def write(self, *args):
        calls.append(("sidebar.write", args))

    def success(self, *args):
        calls.append(("sidebar.success", args))

    def warning(self, *args):
        calls.append(("sidebar.warning", args))

    def error(self, *args):
        calls.append(("sidebar.error", args))

    def button(self, label):
        # The sidebar key-check button has its own flag, separate from
        # the tab buttons, so existing tests are not affected by it.
        calls.append(("sidebar.button", (label,)))
        return fake_streamlit.sidebar_button_pressed


class _FakeStreamlit(types.ModuleType):
    """Records calls; upload and button state are set by each test."""

    def __init__(self):
        super().__init__("streamlit")
        self.sidebar = _Sidebar()
        self.secrets = {}
        self.uploaded = None
        self.button_pressed = False
        self.sidebar_button_pressed = False

    def _record(self, name):
        def fn(*args, **kwargs):
            calls.append((name, args))

        return fn

    def __getattr__(self, name):
        if name in (
            "set_page_config",
            "title",
            "write",
            "caption",
            "header",
            "info",
            "success",
            "warning",
            "error",
            "markdown",
        ):
            return self._record(name)
        raise AttributeError(name)

    def tabs(self, labels):
        calls.append(("tabs", (tuple(labels),)))
        return [_Tab() for _ in labels]

    def file_uploader(self, label, type=None):
        calls.append(("file_uploader", (label, tuple(type or []))))
        return self.uploaded

    def button(self, label):
        calls.append(("button", (label,)))
        return self.button_pressed


fake_streamlit = _FakeStreamlit()
sys.modules["streamlit"] = fake_streamlit

# ---------------------------------------------------------------------------
# Stub `pypdf` — the fake reader returns whatever pages a test sets.
# ---------------------------------------------------------------------------
fake_pypdf = types.ModuleType("pypdf")


class _FakePage:
    def __init__(self, text):
        self._text = text

    def extract_text(self):
        return self._text


class FakePdfReader:
    pages_text = []

    def __init__(self, stream):
        self.pages = [_FakePage(t) for t in FakePdfReader.pages_text]


fake_pypdf.PdfReader = FakePdfReader
sys.modules["pypdf"] = fake_pypdf

# ---------------------------------------------------------------------------
# Real code under test (groq_client imports `groq` lazily, so no stub
# for it is needed here — ask_text/ask_vision are monkeypatched).
# ---------------------------------------------------------------------------
import app  # noqa: E402
from src import config, groq_client, report_reader  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAMPLE_PDF = b"%PDF-fake-bytes"
SAMPLE_JPG = b"\xff\xd8\xff-fake-jpeg"
SAMPLE_PNG = b"\x89PNG\r\n\x1a\nfake-png"


class _FakeUpload:
    def __init__(self, name, data):
        self.name = name
        self._data = data

    def read(self):
        return self._data


def _call_names(name):
    return [args for call_name, args in calls if call_name == name]


class ValidateUploadTests(unittest.TestCase):
    def test_empty_file_rejected(self):
        self.assertIn("empty", report_reader.validate_upload(b"", "r.pdf"))

    def test_oversized_file_rejected(self):
        big = b"x" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
        error = report_reader.validate_upload(big, "report.pdf")
        self.assertIn(str(config.MAX_UPLOAD_MB), error)

    def test_exactly_max_size_allowed(self):
        exact = SAMPLE_PDF + b"x" * (
            config.MAX_UPLOAD_MB * 1024 * 1024 - len(SAMPLE_PDF)
        )
        self.assertIsNone(report_reader.validate_upload(exact, "report.pdf"))

    def test_wrong_extension_rejected(self):
        error = report_reader.validate_upload(b"data", "report.txt")
        self.assertIn("not supported", error)

    def test_no_extension_rejected(self):
        self.assertIsNotNone(report_reader.validate_upload(b"data", "report"))

    def test_no_filename_rejected(self):
        self.assertIsNotNone(report_reader.validate_upload(b"data", None))

    def test_pdf_jpg_png_allowed(self):
        for name, data in (
            ("a.pdf", SAMPLE_PDF),
            ("b.jpg", SAMPLE_JPG),
            ("c.jpeg", SAMPLE_JPG),
            ("d.png", SAMPLE_PNG),
        ):
            self.assertIsNone(report_reader.validate_upload(data, name), name)

    def test_uppercase_extension_allowed(self):
        self.assertIsNone(report_reader.validate_upload(SAMPLE_PDF, "R.PDF"))

    def test_renamed_file_rejected_by_content(self):
        # A text file renamed to .pdf must not pass on its name alone.
        error = report_reader.validate_upload(b"just some text", "report.pdf")
        self.assertIn("does not look like", error)

    def test_pdf_bytes_named_as_photo_rejected(self):
        error = report_reader.validate_upload(SAMPLE_PDF, "report.jpg")
        self.assertIn("does not look like", error)

    def test_photo_bytes_named_as_pdf_rejected(self):
        error = report_reader.validate_upload(SAMPLE_PNG, "report.pdf")
        self.assertIn("does not look like", error)


class ExtractPdfTextTests(unittest.TestCase):
    def test_joins_pages(self):
        FakePdfReader.pages_text = ["Hemoglobin 12.5 g/dL\n", "WBC 7000\n"]
        self.assertEqual(
            report_reader.extract_pdf_text(SAMPLE_PDF),
            "Hemoglobin 12.5 g/dL\n\nWBC 7000\n",
        )

    def test_skips_empty_and_none_pages(self):
        FakePdfReader.pages_text = [None, "   ", "Sugar 90"]
        self.assertEqual(report_reader.extract_pdf_text(SAMPLE_PDF), "Sugar 90")

    def test_no_text_returns_empty(self):
        FakePdfReader.pages_text = []
        self.assertEqual(report_reader.extract_pdf_text(SAMPLE_PDF), "")


class PromptTests(unittest.TestCase):
    def test_report_prompt_names_language_and_report(self):
        prompt = report_reader.build_report_prompt("ur", "Hb 12.5")
        self.assertIn("Urdu", prompt)
        self.assertIn("Hb 12.5", prompt)
        self.assertIn("high or low", prompt)
        self.assertIn("Do not give a diagnosis", prompt)

    def test_report_prompt_does_not_repeat_system_prompt(self):
        # The system prompt travels as its own message; repeating it
        # inside the user prompt would waste tokens and confuse the model.
        prompt = report_reader.build_report_prompt("en", "Hb 12.5")
        self.assertNotIn("You are MediAssist", prompt)

    def test_unknown_language_falls_back_to_english(self):
        prompt = report_reader.build_report_prompt("xx", "Hb 12.5")
        self.assertIn("English", prompt)

    def test_photo_prompt_says_not_to_guess(self):
        prompt = report_reader.build_photo_prompt("en")
        self.assertIn("English", prompt)
        self.assertIn("instead of guessing", prompt)
        self.assertIn("Do not give a diagnosis", prompt)


class ExplainReportTests(unittest.TestCase):
    def setUp(self):
        FakePdfReader.pages_text = ["Hemoglobin 12.5 g/dL"]

    def test_pdf_uses_text_model_with_report_text(self):
        seen = {}

        def fake_ask_text(client, messages):
            seen["messages"] = messages
            return "explained"

        with mock.patch.object(groq_client, "ask_text", fake_ask_text):
            result = report_reader.explain_report(
                object(), "ur", SAMPLE_PDF, "report.pdf"
            )
        self.assertEqual(result, "explained")
        messages = seen["messages"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertEqual(messages[0]["content"], config.SYSTEM_PROMPT)
        self.assertIn("Hemoglobin 12.5", messages[1]["content"])
        self.assertIn("Urdu", messages[1]["content"])

    def test_jpg_uses_vision_model_as_jpeg(self):
        seen = {}

        def fake_ask_vision(client, prompt, image_bytes, mime_type="image/jpeg"):
            seen.update(prompt=prompt, mime=mime_type, data=image_bytes)
            return "seen"

        with mock.patch.object(groq_client, "ask_vision", fake_ask_vision):
            result = report_reader.explain_report(
                object(), "en", SAMPLE_JPG, "report.jpg"
            )
        self.assertEqual(result, "seen")
        self.assertEqual(seen["mime"], "image/jpeg")
        self.assertEqual(seen["data"], SAMPLE_JPG)
        self.assertIn("English", seen["prompt"])

    def test_png_uses_vision_model_as_png(self):
        seen = {}

        def fake_ask_vision(client, prompt, image_bytes, mime_type="image/jpeg"):
            seen["mime"] = mime_type
            return "seen"

        with mock.patch.object(groq_client, "ask_vision", fake_ask_vision):
            report_reader.explain_report(object(), "en", SAMPLE_PNG, "r.png")
        self.assertEqual(seen["mime"], "image/png")

    def test_no_client_is_a_friendly_error(self):
        with self.assertRaisesRegex(ValueError, "No Groq API key"):
            report_reader.explain_report(None, "ur", SAMPLE_PDF, "r.pdf")

    def test_scanned_pdf_tells_user_to_send_a_photo(self):
        FakePdfReader.pages_text = []
        with self.assertRaisesRegex(ValueError, "as a photo"):
            report_reader.explain_report(object(), "ur", SAMPLE_PDF, "r.pdf")

    def test_bad_file_type_is_a_friendly_error(self):
        with self.assertRaisesRegex(ValueError, "not supported"):
            report_reader.explain_report(object(), "ur", b"x", "r.txt")

    def test_oversized_file_is_a_friendly_error(self):
        big = b"x" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, str(config.MAX_UPLOAD_MB)):
            report_reader.explain_report(object(), "ur", big, "r.pdf")


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        calls.clear()
        fake_streamlit.uploaded = None
        fake_streamlit.button_pressed = False
        fake_streamlit.sidebar_button_pressed = False

    def test_main_runs_with_no_upload(self):
        with mock.patch.object(
            groq_client, "get_api_key", return_value="fake-key"
        ):
            app.main()
        self.assertTrue(_call_names("file_uploader"))
        self.assertFalse(_call_names("markdown"))

    def test_main_explains_uploaded_report(self):
        seen = {}
        fake_streamlit.uploaded = _FakeUpload("report.pdf", SAMPLE_PDF)
        fake_streamlit.button_pressed = True

        def fake_explain(client, language, data, filename):
            seen.update(language=language, data=data, filename=filename)
            return "Fake explanation."

        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
            mock.patch.object(report_reader, "explain_report", fake_explain),
        ):
            app.main()
        self.assertEqual(seen["language"], "ur")  # Urdu is the default
        self.assertEqual(seen["data"], SAMPLE_PDF)
        self.assertEqual(seen["filename"], "report.pdf")
        self.assertIn(("Fake explanation.",), _call_names("markdown"))

    def test_main_warns_when_no_key_instead_of_explaining(self):
        fake_streamlit.uploaded = _FakeUpload("report.pdf", SAMPLE_PDF)
        fake_streamlit.button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value=None),
            mock.patch.object(groq_client, "get_client", return_value=None),
            mock.patch.object(
                report_reader, "explain_report",
                side_effect=AssertionError("must not be called"),
            ),
        ):
            app.main()
        self.assertTrue(_call_names("warning"))
        self.assertFalse(_call_names("markdown"))

    def test_main_shows_friendly_error_on_bad_upload(self):
        fake_streamlit.uploaded = _FakeUpload("report.txt", b"x")
        fake_streamlit.button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
        ):
            app.main()  # real explain_report: .txt is rejected by validate
        errors = _call_names("error")
        self.assertTrue(errors)
        self.assertIn("not supported", errors[0][0])

    def test_key_check_button_shows_success(self):
        fake_streamlit.sidebar_button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
            mock.patch.object(
                groq_client, "check_connection", return_value=None
            ),
        ):
            app.main()
        self.assertIn(
            ("Key works — Groq answered.",), _call_names("sidebar.success")
        )

    def test_key_check_button_shows_error(self):
        fake_streamlit.sidebar_button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
            mock.patch.object(
                groq_client,
                "check_connection",
                return_value="The Groq API key looks wrong or expired.",
            ),
        ):
            app.main()
        errors = _call_names("sidebar.error")
        self.assertTrue(errors)
        self.assertIn("wrong or expired", errors[0][0])


class RepoHygieneTests(unittest.TestCase):
    def test_no_real_api_key_in_repo_files(self):
        # The only "gsk_..." string allowed anywhere is the placeholder
        # gsk_your_groq_api_key_here; a real key must never be committed.
        import re

        for dirpath, _, filenames in os.walk(REPO_ROOT):
            if "__pycache__" in dirpath:
                continue
            for name in filenames:
                path = os.path.join(dirpath, name)
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
                for found in re.findall(r"gsk_[A-Za-z0-9_]+", text):
                    self.assertEqual(
                        found,
                        "gsk_your_groq_api_key_here",
                        f"unexpected key-like string in {path}",
                    )


if __name__ == "__main__":
    unittest.main()
