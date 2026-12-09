"""MediAssist AI — Streamlit app skeleton (Day 2) + Report Reader (Day 3)
+ Medicine Photo Info (Day 4) + tests & polish (Day 5)
+ key check button (Day 6).

Day 2 (2026-12-06): language selector, API-key status and the two
feature sections as placeholders. Day 3 adds the Lab Report Reader;
Day 4 adds Medicine Photo Info; Day 5 removes the duplicated
tab code (both tabs now share one helper). Day 6 adds a "Check my key"
button in the sidebar, so a key problem shows up before the user
uploads anything. Nothing is diagnosed here
and no data is stored: uploads are processed and then discarded.
"""

import streamlit as st

from src import config, groq_client, medicine_info, report_reader

NO_KEY_MESSAGE = (
    "No Groq API key yet. Add it to .streamlit/secrets.toml "
    "or set the GROQ_API_KEY environment variable."
)


def _run_feature(client, feature_fn, file_bytes, filename, language_code,
                 error_message):
    """Run one feature (report or medicine) and show the result.

    Shared by both tabs, so the no-key warning, the friendly errors
    and the answer rendering live in one place: warns when no key is
    set, shows friendly errors (raw errors never reach the page), and
    renders the AI answer as plain markdown (HTML escaped by default),
    so nothing from the AI can run as page markup.
    """
    if client is None:
        st.warning(NO_KEY_MESSAGE)
        return
    try:
        answer = feature_fn(client, language_code, file_bytes, filename)
        st.markdown(answer)
    except ValueError as error:
        st.error(str(error))
    except Exception:
        st.error(error_message)


def main():
    st.set_page_config(page_title="MediAssist AI", page_icon="💊")
    st.title("MediAssist AI")
    st.write(
        "Upload a lab report and get a simple explanation, "
        "or take a photo of a medicine and learn what it is for."
    )

    language_code = st.sidebar.selectbox(
        "Language / زبان",
        options=list(config.LANGUAGES.keys()),
        format_func=lambda code: config.LANGUAGES[code],
        index=list(config.LANGUAGES.keys()).index(config.DEFAULT_LANGUAGE),
    )
    st.sidebar.write(f"Answer language: {config.LANGUAGES[language_code]}")

    if groq_client.get_api_key():
        st.sidebar.success("Groq API key is set.")
        if st.sidebar.button("Check my key"):
            problem = groq_client.check_connection(groq_client.get_client())
            if problem is None:
                st.sidebar.success("Key works — Groq answered.")
            else:
                st.sidebar.error(problem)
    else:
        st.sidebar.warning(NO_KEY_MESSAGE)

    tab_report, tab_medicine = st.tabs(
        ["Lab Report Reader", "Medicine Photo Info"]
    )
    with tab_report:
        st.header("Lab Report Reader")
        uploaded = st.file_uploader(
            "Upload your lab report (PDF or photo)",
            type=["pdf", "jpg", "jpeg", "png"],
        )
        if uploaded is not None and st.button("Explain my report"):
            _run_feature(
                groq_client.get_client(),
                report_reader.explain_report,
                uploaded.read(),
                uploaded.name,
                language_code,
                "Something went wrong while reading the report. "
                "Please try again.",
            )
    with tab_medicine:
        st.header("Medicine Photo Info")
        uploaded_medicine = st.file_uploader(
            "Take a photo of the medicine strip or box",
            type=["jpg", "jpeg", "png"],
        )
        if uploaded_medicine is not None and st.button("Identify this medicine"):
            _run_feature(
                groq_client.get_client(),
                medicine_info.identify_medicine,
                uploaded_medicine.read(),
                uploaded_medicine.name,
                language_code,
                "Something went wrong while reading the photo. "
                "Please try again.",
            )

    st.caption(
        "MediAssist does not diagnose you and does not replace a doctor "
        "or a pharmacist. Always check with a real doctor."
    )


if __name__ == "__main__":
    main()
