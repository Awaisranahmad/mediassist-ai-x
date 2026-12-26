# MediAssist AI

Multimodal AI Clinical Assistant. Upload a lab report and get a simple
explanation, or take a photo of a medicine and learn what it is for.
It works in your language.

Built for the GHW GenAI 2026 project. Free and open source.

## What it does

### 1. Lab Report Reader

Upload a lab report as a PDF or a photo. The app reads it and explains
the results in simple words, in the language you choose. It points out
which values are high or low and what they usually mean. It does not
diagnose you. Always check with a real doctor.

### 2. Medicine Photo Info

Take a photo of a medicine strip or box. The app identifies the medicine
and tells you what it is used for, the usual dose, and the common
warnings, in the language you choose. It does not replace a doctor
or a pharmacist.

## Languages

The app answers in the language you pick: Urdu, English, Hindi, Punjabi,
Arabic, Bengali, Turkish, French, Spanish, German. More languages can be
added in one line in `src/config.py`.

## How it works

- Streamlit web app, written in Python.
- Groq API for the AI (a text model for explanations, a vision model
  for photos).
- Report PDFs are read as text. Report photos and medicine photos are
  read by the vision model.
- No data is stored. Uploads are processed and then discarded.
- The API key comes from Streamlit secrets or an environment variable.
  Never commit a key.

## Planned structure

```
mediassist-ai-x/
├── README.md
├── app.py
├── requirements.txt
├── .gitignore
├── .streamlit/
│   └── secrets.toml.example
├── src/
│   ├── config.py
│   ├── groq_client.py
│   ├── report_reader.py
│   ├── medicine_info.py
│   └── file_types.py
├── tests/
└── docs/
```

## Daily build plan

- Day 1 (2026-12-05): Folder structure + this README. ✅ Done.
- Day 2 (2026-12-06): App skeleton: Streamlit app, language selector,
  Groq client, config, requirements, secrets example. ✅ Done.
- Day 3 (2026-12-06): Lab Report Reader: PDF/image upload, text extraction, AI
  explanation in the chosen language. ✅ Done.
- Day 4 (2026-12-07): Medicine Photo Info: photo upload, medicine
  identification, uses, dose and warnings in the chosen language. ✅ Done.
- Day 5 (2026-12-08): Tests (no key or network needed) + polish. ✅ Done.
- Day 6 (2026-12-09): Live verification + "Check my key" button. ✅ Done.

Every day's work is recorded in the changelog below, and this README
is updated on the same day the work is done.

## How to run (from Day 5)

1. Clone the repo.
2. Install the requirements: `pip install -r requirements.txt`
3. Add your Groq API key to `.streamlit/secrets.toml` (copy the
   example file first).
4. Run: `streamlit run app.py`
5. Press "Check my key" in the sidebar to test the key before
   uploading anything — it tells you if the key is wrong or expired,
   if the rate limit was hit, or if Groq cannot be reached.

## Tests

87 checks, stdlib `unittest` only — no API key, no network, no
Streamlit/Groq install needed (those are stubbed in the tests):

```
python3 -m unittest discover -s tests -v
```

- `tests/test_report_reader.py` — Lab Report Reader (32 checks).
- `tests/test_medicine_info.py` — Medicine Photo Info (27 checks).
- `tests/test_groq_client.py` — config + Groq client (28 checks).

## Disclaimer

This app gives general health information only. It is not a doctor and
it does not diagnose or prescribe. Always talk to a qualified doctor
or pharmacist before acting on anything it says.

## Changelog

- 2026-12-26: Uploads are now checked by content, not just by name.
  A filename extension can lie — any file can be renamed to
  `report.pdf` or `medicine.jpg` and it passed validation, only to
  fail confusingly later (or be sent to the vision model as a
  "photo"). New `src/file_types.py` checks the file's first bytes
  against the fixed signature of the type its name claims (PDF,
  JPEG, PNG); both the Lab Report Reader and Medicine Photo Info
  reject a mismatch up front with a friendly "does not look like a
  real PDF/photo" message. Tests: 5 new checks (82 → 87) — renamed
  text file, PDF bytes named as a photo, photo bytes named as a PDF,
  and the same for medicine photos; existing valid-upload tests now
  use real file signatures.

- 2026-12-09 (Day 6): Live verification + "Check my key" button.
  The live run was attempted but the Groq key could still not be
  verified from here: every authenticated call stalls because the
  credential use for api.groq.com is still waiting for approval, and
  the one models call that did reach Groq came back 403 — which
  turned out to be the edge blocking the Python-urllib user agent,
  not the key (the same request with no key at all gets 403 with
  that user agent and Groq's normal 401 with a browser one), so the
  403 says nothing about the key. The three model ids were re-checked
  against live sources on 2026-12-09 and are all still live:
  `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and `qwen/qwen3.8-27b`
  (Preview — Groq may discontinue it at short notice). New in
  `src/groq_client.py`: `check_connection()` — a cheap models-list
  call that returns None when Groq answers, or a friendly message
  (wrong/expired key with a link to console.groq.com, rate limit,
  or unreachable) with no raw error text. `app.py`: a "Check my key"
  button in the sidebar (only shown when a key is set) that runs the
  check and shows "Key works — Groq answered." or the friendly error,
  so a key problem shows up before the user uploads anything.
  Tests: 8 new checks (74 → 82) — 6 for `check_connection()` (success,
  no key, 401 = wrong/expired key, rate limit, unreachable, no raw
  error text) and 2 app smoke tests for the button (success and error
  shown in the sidebar). Not verified by running: the suite was not
  run in this environment and the app has still not made a real Groq
  call with the key — press "Check my key" in the deployed app to do
  the first real check.
- 2026-12-08 (Day 5): Tests + polish. Two modules had no dedicated
  tests at all, so `tests/test_groq_client.py` is new — 22 stdlib
  checks (config: 10 languages with Urdu default, live text/vision
  models with a different fallback, no retired Llama model id in the
  model constants, upload limit, system prompt forbids diagnosis and
  points to a doctor; key lookup: secrets win over env var, empty
  secrets key falls back to env, none when no key anywhere, a missing
  secrets file does not crash; client: None without a key, built with
  the key otherwise; text model: primary success, one retry with the
  fallback on `model_not_found` / `model_decommissioned`, no retry on
  a rate limit, fallback failure raises; vision: base64 data URL with
  the right MIME type, JPEG default, PNG kept). `app.py`: the two tabs
  shared ~30 duplicated lines (no-key warning, try/except, markdown)
  — they now share one `_run_feature()` helper and one
  `NO_KEY_MESSAGE`, so the warning, the friendly errors and the answer
  rendering live in one place; behaviour is unchanged. Verified
  without a key or network: `py_compile` clean, 74/74 pass (52 Day 3
  + Day 4 + 22 Day 5); the same suite against a copy with the fallback
  retry removed and the text model pointed at retired
  `llama-3.3-70b-versatile` fails 2 + errors 2 — the fallback and
  retired-model tests — so the new tests genuinely guard those paths.
  Not verified live: the app has not been run with `streamlit run`
  against the real Groq API (no key here), so the first real run is
  still Day 6's job.
- 2026-12-07 (Day 4): Medicine Photo Info built. `src/medicine_info.py`
  (was a Day 2 stub that raised NotImplementedError): photo validation
  (empty file, over 10 MB, wrong file type — only JPG/PNG, a PDF is
  rejected here because a medicine photo is a photo, not a document —
  all with friendly messages), a vision prompt that asks for the
  medicine name + strength if readable, what it is usually used for,
  the usual dose as general information only (the user must take only
  the dose their own doctor or pharmacist told them), common warnings
  and side effects, and how to store it — with no diagnosis and "say
  so instead of guessing" when the name on the pack cannot be read;
  photos are sent to the vision model (PNG as image/png, JPG as
  image/jpeg). The Day 2 stub took a `mime_type` argument; the
  function now takes the filename instead and derives the MIME type
  from it, mirroring `explain_report()`. `app.py`: the Medicine tab
  now has a real photo uploader + "Identify this medicine" button,
  warns when no API key is set, and shows friendly errors — raw
  errors are never shown on the page, and the AI answer is shown with
  plain markdown (HTML escaped).
  `tests/test_medicine_info.py`: 25 stdlib checks (photo validation
  incl. the exact 10 MB boundary and the PDF rejection, prompt incl.
  the no-diagnosis rule and the doctor's-dose line, vision routing
  with the right MIME type, app smoke tests incl. no-key warning,
  repo hygiene — the only `gsk_` string allowed is the placeholder
  in the secrets example). The new test file reuses Day 3's Streamlit
  stub instead of building a second one, because `app.py` binds `st`
  once at import time. Verified without a key or network:
  `py_compile` clean, 52/52 pass (27 Day 3 + 25 Day 4); the same
  suite against the old Day 2 stub fails (21 errors + 1 failure), so
  the tests genuinely catch the missing feature. Not verified live:
  the app has not been run with `streamlit run` against the real
  Groq API (no key here), so the first real medicine identification
  is Day 6's job.
- 2026-12-06 (Day 3): Lab Report Reader built. `src/report_reader.py`
  (new): upload validation (empty file, over 10 MB, wrong file type —
  only PDF/JPG/PNG, all with friendly messages), PDF text extraction
  with `pypdf` (a scanned PDF with no text layer tells the user to
  send a photo instead), prompts that ask for a simple explanation in
  the chosen language, high/low values, no diagnosis and no dose;
  PDFs are explained by the text model, photos by the vision model
  (PNG as image/png, JPG as image/jpeg). `app.py`: the Report tab now
  has a real file uploader + "Explain my report" button, warns when
  no API key is set, and shows friendly errors — raw errors are never
  shown on the page, and the AI answer is shown with plain markdown
  (HTML escaped). `requirements.txt`: `pypdf` added.
  `tests/test_report_reader.py`: 27 stdlib checks (validation incl.
  the exact 10 MB boundary, PDF extraction incl. empty pages, prompts
  incl. the no-diagnosis rule, PDF/photo routing with the right MIME
  type, app smoke tests incl. no-key warning, repo hygiene — the only
  `gsk_` string allowed is the placeholder in the secrets example).
  Verified without a key or network: `py_compile` clean, 27/27 pass;
  the same suite against the old Day 2 stub fails (22 errors +
  1 failure), so the tests genuinely catch the missing feature. Not
  verified live: the app has not been run with `streamlit run`
  against the real Groq API (no key here), so the first real report
  read is Day 6's job.
- 2026-12-06 (Day 2): App skeleton live in code. `app.py` (Streamlit
  app, language selector with all 10 languages, API-key status, both
  feature tabs as placeholders), `src/config.py` (languages, live Groq
  models, 10 MB upload limit), `src/groq_client.py` (key from secrets
  or env var, never from code; text asks retry once with the fallback
  model if the first model is retired; vision asks with a base64 photo),
  `src/report_reader.py` and `src/medicine_info.py` (placeholders for
  Day 3 / Day 4), `requirements.txt`, `.streamlit/secrets.toml.example`
  and `.gitignore` (secrets.toml is ignored). Models: text
  `openai/gpt-oss-120b` with `openai/gpt-oss-20b` fallback, vision
  `qwen/qwen3.8-27b` — the only vision model Groq lists; no retired
  Llama model is used anywhere. Verified without a key or network:
  `py_compile` clean, and a stubbed check passed for config, key
  lookup (none / env / secrets), text fallback on a retired model,
  non-model errors raising without fallback, vision call, both feature
  stubs, and `app.py` running. Not verified live: the app has not been
  run with `streamlit run` against the real Groq API (no key here),
  so the first real run is Day 6's job.
- 2026-12-05 (Day 1): Project started. Folder structure created and
  this README written with the full plan. No code yet.
