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

- Day 1 (2026-12-05): Folder structure + this README.
- Day 2: App skeleton: Streamlit app, language selector, Groq client,
  config, requirements, secrets example.
- Day 3: Lab Report Reader: PDF/image upload, text extraction, AI
  explanation in the chosen language.
- Day 4: Medicine Photo Info: photo upload, medicine identification,
  uses, dose and warnings in the chosen language.
- Day 5: Tests (no key or network needed) + polish.
- Day 6: Live run and verify, fix issues, final README update.

Every day's work is recorded in the changelog below, and this README
is updated on the same day the work is done.

## How to run (from Day 2)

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

- 2026-12-05 (Day 1): Project started. Folder structure created and
  this README written with the full plan. No code yet.
