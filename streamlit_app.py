import glob
import os
import time
from typing import Any
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Professor Ayesha's AI Teaching Agent",
    page_icon="🎓",
    layout="wide",
)

API_KEY = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
if not API_KEY:
    st.error("GEMINI_API_KEY is missing in Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=API_KEY)
MODEL_CANDIDATES = ["gemini-3.5-flash-lite", "gemini-3-flash"]

SUBJECT_CONFIG: dict[str, dict[str, Any]] = {
    "Virtual Reality": {
        "code": "VR",
        "keywords": ["vr", "virtual", "reality", "xr", "hmd"],
        "bg": "linear-gradient(135deg, #DBEAFE 0%, #E0F2FE 55%, #CCFBF1 100%)",
        "accent": "#0F766E",
    },
    "Internet of Things": {
        "code": "IoT",
        "keywords": ["iot", "mqtt", "sensor", "arduino", "lora", "zigbee"],
        "bg": "linear-gradient(135deg, #DCFCE7 0%, #E0F2FE 55%, #ECFCCB 100%)",
        "accent": "#047857",
    },
    "Deep Learning": {
        "code": "DL",
        "keywords": ["dl", "deep", "cnn", "rnn", "lstm", "transformer", "gan"],
        "bg": "linear-gradient(135deg, #EDE9FE 0%, #E0E7FF 55%, #FCE7F3 100%)",
        "accent": "#5B21B6",
    },
}

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 60%, #F1F5F9 100%);
            color: #0F172A;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #EDF2F7 0%, #F8FAFC 100%);
            border-right: 1px solid #CBD5E1;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def discover_pdfs() -> list[str]:
    roots = [d for d in ["syllabus", "knowledge_base", "pdfs", "."] if os.path.isdir(d)]
    found: list[str] = []
    for r in roots:
        for p in glob.glob(os.path.join(r, "**", "*.pdf"), recursive=True):
            ap = os.path.abspath(p)
            if ap not in found:
                found.append(ap)
    return sorted(found)


def route_pdfs(paths: list[str], subject: str) -> list[str]:
    cfg = SUBJECT_CONFIG[subject]
    return [
        p
        for p in paths
        if subject.lower() in p.lower()
        or cfg["code"].lower() in os.path.basename(os.path.dirname(p)).lower()
        or any(k in p.lower() for k in cfg["keywords"])
    ]


@st.cache_resource(show_spinner="Uploading subject PDFs...")
def upload_pdfs_cached(paths: tuple[str, ...]):
    out = []
    for p in paths:
        f = client.files.upload(file=p)
        while getattr(f, "state", None) and str(f.state).endswith("PROCESSING"):
            time.sleep(1)
            f = client.files.get(name=f.name)
        out.append((os.path.basename(p), f))
    return out


def google_search_fallback(query: str) -> str:
    for m in MODEL_CANDIDATES:
        try:
            res = client.models.generate_content(
                model=m,
                contents=(
                    "Answer this academic question clearly in English ONLY "
                    f"(no Urdu/Hindi words) using Google Search:\n{query}"
                ),
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                    temperature=0.2,
                ),
            )
            if res.text:
                return f"**[From Google Search — Out of Syllabus]**\n\n{res.text.strip()}"
        except Exception:
            continue
    return "Google Search fallback could not complete right now."


def ask_agent(contents: list[Any], user_q: str, subject: str, mode: str, pdf_names: list[str]) -> str:
    sys_inst = (
        f"You are Professor Ayesha's AI Teaching Agent for {subject}. Mode: {mode}. "
        f"Matched PDFs: {', '.join(pdf_names) if pdf_names else 'None'}. "
        "STRICT RULES: "
        "1) Answer strictly in clear academic English ONLY — even if the user writes in Urdu, Roman Urdu, or Hindi, do NOT use any Urdu words. "
        f"2) Stay strictly isolated to {subject}; never mix topics from other subjects. "
        "3) Answer from the uploaded subject PDFs first. If the question is NOT covered in the PDFs or is out of syllabus, start your response with 'OUT_OF_SYLLABUS:' and briefly explain why."
    )
    last_err = "No response generated."
    for m in MODEL_CANDIDATES:
        try:
            res = client.models.generate_content(
                model=m,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=sys_inst,
                    temperature=0.2,
                ),
            )
            text = (res.text or "").strip()
            if text:
                if not pdf_names or "OUT_OF_SYLLABUS:" in text or "out of syllabus" in text.lower():
                    web_ans = google_search_fallback(user_q)
                    cleaned = text.replace("OUT_OF_SYLLABUS:", "").strip()
                    return f"{cleaned}\n\n{web_ans}" if cleaned else web_ans
                return text
        except Exception as e:
            last_err = str(e)
    return f"Model error: {last_err}"


with st.sidebar:
    st.title("Professor Ayesha")
    st.caption("B.Tech & M.Tech AI Teaching Agent")
    subject = st.selectbox("Subject", list(SUBJECT_CONFIG.keys()))
    mode = st.radio("Mode", ["Doubt Solver", "Topic Summary", "Practice Quiz", "Viva"])

    matched_paths = route_pdfs(discover_pdfs(), subject)
    uploaded_pairs = upload_pdfs_cached(tuple(matched_paths)) if matched_paths else []
    pdf_names = [n for n, _ in uploaded_pairs]
    pdf_files = [f for _, f in uploaded_pairs]

    st.markdown("---")
    st.caption(f"Matched PDFs: {len(pdf_names)}")
    for n in pdf_names:
        st.write(f"• {n}")

    if st.button("Clear Chat", use_container_width=True):
        st.session_state.pop(f"chat_{subject}_{mode}", None)
        st.rerun()

cfg = SUBJECT_CONFIG[subject]
st.markdown(
    f"""
    <div style="background:{cfg['bg']}; padding:20px 24px; border-radius:16px; border:1px solid #CBD5E1; margin-bottom:16px;">
        <h2 style="margin:0; color:#0F172A;">Professor Ayesha's AI Teaching Agent</h2>
        <p style="margin:6px 0 0 0; color:{cfg['accent']}; font-weight:700;">
            {subject} — {mode} • {cfg['code']} Track • English Only + Google Search
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

state_key = f"chat_{subject}_{mode}"
st.session_state.setdefault(state_key, [])

prompt = st.chat_input(f"Ask a {subject} question (English reply only)...")
if prompt:
    contents: list[Any] = [*pdf_files, prompt]
    with st.spinner(f"Thinking for {subject}..."):
        answer = ask_agent(contents, prompt, subject, mode, pdf_names)
    st.session_state[state_key].insert(0, (prompt, answer))

for q, a in st.session_state[state_key]:
    st.markdown(f"**Q:** {q}")
    st.markdown(a)
    st.divider()
