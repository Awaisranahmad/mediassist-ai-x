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
│   └── medicine_info.py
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
- Day 5: Tests (no key or network needed) + polish.
- Day 6: Live run and verify, fix issues, final README update.

Every day's work is recorded in the changelog below, and this README
is updated on the same day the work is done.

## How to run (from Day 4)

1. Clone the repo.
2. Install the requirements: `pip install -r requirements.txt`
3. Add your Groq API key to `.streamlit/secrets.toml` (copy the
   example file first).
4. Run: `streamlit run app.py`

## Disclaimer

This app gives general health information only. It is not a doctor and
it does not diagnose or prescribe. Always talk to a qualified doctor
or pharmacist before acting on anything it says.

## Changelog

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
