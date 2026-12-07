"""MediAssist AI — Streamlit app skeleton (Day 2) + Report Reader (Day 3)
+ Medicine Photo Info (Day 4).

Day 2 (2026-12-06): language selector, API-key status and the two
feature sections as placeholders. Day 3 adds the Lab Report Reader;
Day 4 adds Medicine Photo Info. Nothing is diagnosed here and no data
is stored: uploads are processed and then discarded.
"""

import streamlit as st

from src import config, groq_client, medicine_info, report_reader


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
    else:
        st.sidebar.warning(
            "No Groq API key yet. Add it to .streamlit/secrets.toml "
            "or set the GROQ_API_KEY environment variable."
        )

    tab_report, tab_medicine = st.tabs(
        ["Lab Report Reader", "Medicine Photo Info"]
    )
    with tab_report:
        st.header("Lab Report Reader")
        uploaded = st.file_uploader(
            "Upload your lab report (PDF or photo)",
            type=["pdf", "jpg", "jpeg", "png"],
        )
        if uploaded is not None:
            if st.button("Explain my report"):
                client = groq_client.get_client()
                if client is None:
                    st.warning(
                        "No Groq API key yet. Add it to "
                        ".streamlit/secrets.toml or set the "
                        "GROQ_API_KEY environment variable."
                    )
                else:
                    try:
                        explanation = report_reader.explain_report(
                            client,
                            language_code,
                            uploaded.read(),
                            uploaded.name,
                        )
                        # Plain markdown (HTML is escaped by default),
                        # so nothing from the AI can run as page markup.
                        st.markdown(explanation)
                    except ValueError as error:
                        st.error(str(error))
                    except Exception:
                        st.error(
                            "Something went wrong while reading the "
                            "report. Please try again."
                        )
    with tab_medicine:
        st.header("Medicine Photo Info")
        uploaded_medicine = st.file_uploader(
            "Take a photo of the medicine strip or box",
            type=["jpg", "jpeg", "png"],
        )
        if uploaded_medicine is not None:
            if st.button("Identify this medicine"):
                client = groq_client.get_client()
                if client is None:
                    st.warning(
                        "No Groq API key yet. Add it to "
                        ".streamlit/secrets.toml or set the "
                        "GROQ_API_KEY environment variable."
                    )
                else:
                    try:
                        info = medicine_info.identify_medicine(
                            client,
                            language_code,
                            uploaded_medicine.read(),
                            uploaded_medicine.name,
                        )
                        # Plain markdown (HTML is escaped by default),
                        # so nothing from the AI can run as page markup.
                        st.markdown(info)
                    except ValueError as error:
                        st.error(str(error))
                    except Exception:
                        st.error(
                            "Something went wrong while reading the "
                            "photo. Please try again."
                        )

    st.caption(
        "MediAssist does not diagnose you and does not replace a doctor "
        "or a pharmacist. Always check with a real doctor."
    )


if __name__ == "__main__":
    main()
