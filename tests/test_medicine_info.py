"""Tests for Medicine Photo Info (Day 4) — stdlib only.

No key, no network, no installed Streamlit/Groq: the Streamlit stub
and the app smoke-test helpers live in test_report_reader.py (Day 3)
and are reused here, so both test files drive the SAME fake
Streamlit — app.py binds `st` once at import time, and a second stub
here would leave the other file's smoke tests recording into the
wrong `calls` list. Run from the repo root:

    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from test_report_reader import _FakeUpload, calls, fake_streamlit
except ImportError:  # run as tests.test_medicine_info from the repo root
    from tests.test_report_reader import _FakeUpload, calls, fake_streamlit

import app  # noqa: E402  (imported already by test_report_reader)
from src import config, groq_client, medicine_info, report_reader  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAMPLE_JPG = b"\xff\xd8\xff-fake-jpeg"
SAMPLE_PNG = b"\x89PNG\r\n\x1a\nfake-png"


def _call_names(name):
    return [args for call_name, args in calls if call_name == name]


class ValidatePhotoTests(unittest.TestCase):
    def test_empty_photo_rejected(self):
        self.assertIn("empty", medicine_info.validate_photo(b"", "med.jpg"))

    def test_oversized_photo_rejected(self):
        big = b"x" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
        error = medicine_info.validate_photo(big, "med.jpg")
        self.assertIn(str(config.MAX_UPLOAD_MB), error)

    def test_exactly_max_size_allowed(self):
        exact = SAMPLE_JPG + b"x" * (
            config.MAX_UPLOAD_MB * 1024 * 1024 - len(SAMPLE_JPG)
        )
        self.assertIsNone(medicine_info.validate_photo(exact, "med.jpg"))

    def test_pdf_rejected_a_medicine_photo_is_a_photo(self):
        # A PDF is fine for a lab report, but not here: the medicine
        # feature needs a photo of the strip or box.
        error = medicine_info.validate_photo(b"data", "med.pdf")
        self.assertIn("not supported", error)

    def test_txt_rejected(self):
        error = medicine_info.validate_photo(b"data", "med.txt")
        self.assertIn("not supported", error)

    def test_no_extension_rejected(self):
        self.assertIsNotNone(medicine_info.validate_photo(b"data", "med"))

    def test_no_filename_rejected(self):
        self.assertIsNotNone(medicine_info.validate_photo(b"data", None))

    def test_jpg_jpeg_png_allowed(self):
        for name, data in (
            ("a.jpg", SAMPLE_JPG),
            ("b.jpeg", SAMPLE_JPG),
            ("c.png", SAMPLE_PNG),
        ):
            self.assertIsNone(medicine_info.validate_photo(data, name), name)

    def test_uppercase_extension_allowed(self):
        self.assertIsNone(medicine_info.validate_photo(SAMPLE_JPG, "MED.JPG"))

    def test_renamed_file_rejected_by_content(self):
        # A text file renamed to .jpg must not pass on its name alone.
        error = medicine_info.validate_photo(b"just some text", "med.jpg")
        self.assertIn("does not look like", error)

    def test_png_bytes_named_as_jpg_rejected(self):
        error = medicine_info.validate_photo(SAMPLE_PNG, "med.jpg")
        self.assertIn("does not look like", error)


class PromptTests(unittest.TestCase):
    def test_prompt_names_language_and_asks_name_and_uses(self):
        prompt = medicine_info.build_medicine_prompt("ur")
        self.assertIn("Urdu", prompt)
        self.assertIn("name of the medicine", prompt)
        self.assertIn("usually used for", prompt)

    def test_prompt_asks_dose_but_only_as_general_information(self):
        prompt = medicine_info.build_medicine_prompt("en")
        self.assertIn("usual dose", prompt)
        self.assertIn("their own doctor or pharmacist", prompt)

    def test_prompt_asks_warnings_and_storage(self):
        prompt = medicine_info.build_medicine_prompt("en")
        self.assertIn("warnings", prompt)
        self.assertIn("store", prompt)

    def test_prompt_says_not_to_guess(self):
        prompt = medicine_info.build_medicine_prompt("en")
        self.assertIn("instead of guessing", prompt)

    def test_prompt_forbids_diagnosis(self):
        prompt = medicine_info.build_medicine_prompt("en")
        self.assertIn("Do not give a diagnosis", prompt)

    def test_unknown_language_falls_back_to_english(self):
        prompt = medicine_info.build_medicine_prompt("xx")
        self.assertIn("English", prompt)


class IdentifyMedicineTests(unittest.TestCase):
    def test_jpg_uses_vision_model_as_jpeg(self):
        seen = {}

        def fake_ask_vision(client, prompt, image_bytes, mime_type="image/jpeg"):
            seen.update(prompt=prompt, mime=mime_type, data=image_bytes)
            return "identified"

        with mock.patch.object(groq_client, "ask_vision", fake_ask_vision):
            result = medicine_info.identify_medicine(
                object(), "ur", SAMPLE_JPG, "med.jpg"
            )
        self.assertEqual(result, "identified")
        self.assertEqual(seen["mime"], "image/jpeg")
        self.assertEqual(seen["data"], SAMPLE_JPG)
        self.assertIn("Urdu", seen["prompt"])

    def test_png_uses_vision_model_as_png(self):
        seen = {}

        def fake_ask_vision(client, prompt, image_bytes, mime_type="image/jpeg"):
            seen["mime"] = mime_type
            return "identified"

        with mock.patch.object(groq_client, "ask_vision", fake_ask_vision):
            medicine_info.identify_medicine(object(), "en", SAMPLE_PNG, "m.png")
        self.assertEqual(seen["mime"], "image/png")

    def test_no_client_is_a_friendly_error(self):
        with self.assertRaisesRegex(ValueError, "No Groq API key"):
            medicine_info.identify_medicine(None, "ur", SAMPLE_JPG, "m.jpg")

    def test_pdf_is_a_friendly_error(self):
        with self.assertRaisesRegex(ValueError, "not supported"):
            medicine_info.identify_medicine(object(), "ur", b"x", "m.pdf")

    def test_oversized_photo_is_a_friendly_error(self):
        big = b"x" * (config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, str(config.MAX_UPLOAD_MB)):
            medicine_info.identify_medicine(object(), "ur", big, "m.jpg")

    def test_empty_photo_is_a_friendly_error(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            medicine_info.identify_medicine(object(), "ur", b"", "m.jpg")


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        calls.clear()
        fake_streamlit.uploaded = None
        fake_streamlit.button_pressed = False

    def test_main_identifies_uploaded_medicine_photo(self):
        seen = {}
        fake_streamlit.uploaded = _FakeUpload("panadol.jpg", SAMPLE_JPG)
        fake_streamlit.button_pressed = True

        def fake_identify(client, language, data, filename):
            seen.update(language=language, data=data, filename=filename)
            return "Fake medicine info."

        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
            mock.patch.object(
                report_reader, "explain_report", return_value="Fake report."
            ),
            mock.patch.object(
                medicine_info, "identify_medicine", fake_identify
            ),
        ):
            app.main()
        self.assertEqual(seen["language"], "ur")  # Urdu is the default
        self.assertEqual(seen["data"], SAMPLE_JPG)
        self.assertEqual(seen["filename"], "panadol.jpg")
        self.assertIn(("Fake medicine info.",), _call_names("markdown"))
        # The medicine uploader only accepts photos, not PDFs.
        uploaders = _call_names("file_uploader")
        self.assertIn(
            ("Take a photo of the medicine strip or box", ("jpg", "jpeg", "png")),
            uploaders,
        )

    def test_main_warns_when_no_key_instead_of_identifying(self):
        fake_streamlit.uploaded = _FakeUpload("med.jpg", SAMPLE_JPG)
        fake_streamlit.button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value=None),
            mock.patch.object(groq_client, "get_client", return_value=None),
            mock.patch.object(
                medicine_info,
                "identify_medicine",
                side_effect=AssertionError("must not be called"),
            ),
        ):
            app.main()
        self.assertTrue(_call_names("warning"))
        self.assertFalse(_call_names("markdown"))

    def test_main_shows_friendly_error_on_pdf_in_medicine_tab(self):
        fake_streamlit.uploaded = _FakeUpload("med.pdf", b"%PDF-fake")
        fake_streamlit.button_pressed = True
        with (
            mock.patch.object(groq_client, "get_api_key", return_value="k"),
            mock.patch.object(groq_client, "get_client", return_value=object()),
            mock.patch.object(
                report_reader, "explain_report", return_value="Fake report."
            ),
        ):
            app.main()  # real identify_medicine: a PDF is not a photo
        errors = _call_names("error")
        self.assertTrue(
            any("not supported" in args[0] for args in errors),
            f"expected a 'not supported' error, got {errors}",
        )


class RepoHygieneTests(unittest.TestCase):
    def test_no_real_api_key_in_repo_files(self):
        # Same rule as Day 3: the only "gsk_..." string allowed
        # anywhere is the placeholder gsk_your_groq_api_key_here.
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
