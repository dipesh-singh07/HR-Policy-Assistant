"""Streamlit interface for exploring and verifying HR policy evidence."""

import streamlit as st

from demo import EXAMPLES, sample_answer
from rag_pipeline import AssistantUnavailable, HRPolicyAssistant
from settings import DEMO_PDF, MAX_QUESTION_LENGTH, configured_path

st.set_page_config(page_title="HR Policy Assistant", page_icon="📄", layout="centered")
st.markdown(
    """<style>
    [data-testid="stMainBlockContainer"] {max-width: 53rem; padding-top: 3rem;}
    [data-testid="stChatMessage"] {border: 1px solid #c1ced640; border-radius: 14px; animation: appear .18s ease-out;}
    @keyframes appear { from { opacity: .75; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }
    @media (prefers-reduced-motion: reduce) { [data-testid="stChatMessage"] {animation: none;} }
    @media (max-width: 640px) { [data-testid="stMainBlockContainer"] {padding-top: 2rem;} }
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_resource
def assistant():
    return HRPolicyAssistant()


def render_turn(question, result, error):
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        if error:
            st.error(error)
        elif not result["is_found"]:
            st.warning("Not found")
            st.caption("The available evidence did not support an answer.")
        else:
            st.caption("Verified excerpt" if len(result["sources"]) == 1 else "Verified excerpts")
            for source in result["sources"]:
                st.text(source["snippet"])
                with st.expander(f"Page {source['page']} · {source['section']}"):
                    st.text(source["source"])
                    st.caption("Page numbers refer to the PDF viewer.")


def clear_chat():
    st.session_state.turns = []


if "turns" not in st.session_state:
    clear_chat()

st.title("HR Policy Assistant")
st.write("Find policy answers you can verify in the source document.")

with st.sidebar:
    mode = st.radio("Mode", ["Guided demo", "Ask the indexed policy"], on_change=clear_chat)
    st.divider()
    st.subheader("Source document")
    if mode == "Guided demo":
        st.write("Northwind Studio · Fictional sample")
        st.caption("2 pages · Annual leave and remote work")
        st.download_button("Open sample PDF", DEMO_PDF.read_bytes(),
                           file_name=DEMO_PDF.name, mime="application/pdf")
    else:
        st.write(configured_path("PDF_PATH", DEMO_PDF).name)
        st.caption("Live questions and retrieved excerpts are sent to Gemini.")
    st.button("Reset conversation", on_click=clear_chat, disabled=not st.session_state.turns)

for turn in st.session_state.turns:
    render_turn(*turn)

question = None
if mode == "Guided demo":
    st.caption("Try a prepared example. This mode runs without a Gemini key.")
    for example in EXAMPLES:
        if st.button(example, width="stretch"):
            question = example
else:
    question = st.chat_input("Ask about the indexed policy", max_chars=MAX_QUESTION_LENGTH)
    if not st.session_state.turns:
        st.info("Ask a standalone question about your policy PDF.")

if question:
    result, error = None, None
    with st.spinner("Checking policy evidence…"):
        try:
            result = sample_answer(question) if mode == "Guided demo" else assistant().ask(question)
        except AssistantUnavailable as exc:
            error = str(exc)
        except ValueError:
            error = "The question or document could not be processed. Check the input and try again."
    st.session_state.turns.append((question, result, error))
    st.rerun()
