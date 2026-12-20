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
    st.error("GEMINI_API_KEY is missing. Add it under Streamlit Cloud -> Settings -> Secrets.")
    st.stop()

client = genai.Client(api_key=API_KEY)

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash",
]

SUBJECT_CONFIG: dict[str, dict[str, Any]] = {
    "Virtual Reality": {
        "code": "VR",
        "banner_bg": "linear-gradient(135deg, #DBEAFE 0%, #E0F2FE 55%, #CCFBF1 100%)",
        "banner_text": "#0F172A",
        "accent": "#0F766E",
        "subtitle": "B.Tech Virtual Reality • Headsets, 3D Rendering, Spatial Audio & Presence",
        "keywords": ["vr", "virtual", "reality", "hmd", "stereoscopic", "unity", "xr"],
    },
    "Internet of Things": {
        "code": "IoT",
        "banner_bg": "linear-gradient(135deg, #DCFCE7 0%, #E0F2FE 55%, #ECFCCB 100%)",
        "banner_text": "#0F172A",
        "accent": "#047857",
        "subtitle": "B.Tech Internet of Things • Sensors, MQTT, Edge Nodes, Protocols & Actuators",
        "keywords": ["iot", "internet", "things", "mqtt", "sensor", "zigbee", "lora", "arduino"],
    },
    "Deep Learning": {
        "code": "DL",
        "banner_bg": "linear-gradient(135deg, #EDE9FE 0%, #E0E7FF 55%, #FCE7F3 100%)",
        "banner_text": "#1E1B4B",
        "accent": "#5B21B6",
        "subtitle": "M.Tech Deep Learning • Neural Networks, CNN, RNN, Transformers & Optimization",
        "keywords": ["dl", "deep", "learning", "cnn", "rnn", "lstm", "transformer", "backprop", "gan"],
    },
}

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 55%, #F1F5F9 100%);
            color: #0F172A;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #EDF2F7 0%, #F8FAFC 100%);
            border-right: 1px solid #CBD5E1;
        }
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] .stCaption,
        [data-testid="stSidebar"] summary {
            color: #0F172A !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] [data-baseweb="select"] input {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
            -webkit-text-fill-color: #0F172A !important;
        }
        [data-testid="stSidebar"] [data-baseweb="popover"] li,
        [data-testid="stSidebar"] [data-baseweb="popover"] div {
            color: #0F172A !important;
            background-color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] .stExpander details {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
        }
        .pa-welcome {
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 18px;
            padding: 20px 24px;
            margin-bottom: 16px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04);
        }
        .pa-welcome h3 {
            margin: 0 0 6px 0;
            color: #0F172A;
            font-size: 1.2rem;
            font-weight: 700;
        }
        .pa-welcome p {
            margin: 0;
            color: #334155;
            font-size: 0.96rem;
            line-height: 1.55;
        }
        .pa-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            background: #E0F2FE;
            color: #0369A1;
            margin-bottom: 10px;
        }
        .pa-qa-card {
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 16px;
            padding: 18px 22px;
            margin-bottom: 14px;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
        }
        .pa-q-label {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #0369A1;
            margin-bottom: 4px;
        }
        .pa-q-text {
            font-size: 1.05rem;
            font-weight: 600;
            color: #0F172A;
            margin-bottom: 4px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def discover_pdfs() -> list[str]:
    search_roots = [d for d in ["syllabus", "knowledge_base", "pdfs", "."] if os.path.isdir(d)]
    found: list[str] = []
    for root in search_roots:
        for path in glob.glob(os.path.join(root, "**", "*.pdf"), recursive=True):
            norm = os.path.abspath(path)
            if norm not in found:
                found.append(norm)
    return sorted(found)


def discover_avatar() -> str | None:
    search_roots = [d for d in ["assets", "images", "."] if os.path.isdir(d)]
    for root in search_roots:
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif"):
            matches = sorted(glob.glob(os.path.join(root, ext)))
            if matches:
                return matches[0]
    return None


def route_pdfs_by_subject(all_paths: list[str], subject: str) -> list[str]:
    cfg = SUBJECT_CONFIG[subject]
    matched: list[str] = []
    for p in all_paths:
        low = p.lower()
        parent_folder = os.path.basename(os.path.dirname(p)).lower()
        if (
            subject.lower() in low
            or cfg["code"].lower() in parent_folder
            or any(k in low for k in cfg["keywords"])
        ):
            matched.append(p)
    return matched


@st.cache_resource(show_spinner="Uploading subject PDFs...")
def upload_pdfs_cached(paths: tuple[str, ...]):
    uploaded = []
    for p in paths:
        f = client.files.upload(file=p)
        while getattr(f, "state", None) and str(f.state).endswith("PROCESSING"):
            time.sleep(1)
            f = client.files.get(name=f.name)
        uploaded.append((os.path.basename(p), f))
    return uploaded


def build_agent_tools(active_subject: str, matched_pdf_names: list[str]):
    def lookup_syllabus_coverage(subject: str) -> dict[str, Any]:
        """Inspect PDF syllabus files routed strictly to the requested subject."""
        if subject != active_subject:
            return {
                "status": "blocked",
                "reason": f"Cross-subject access denied. Active subject is {active_subject}.",
            }
        return {
            "status": "ok",
            "subject": active_subject,
            "pdf_count": len(matched_pdf_names),
            "pdfs": matched_pdf_names,
        }

    def save_study_plan(
        subject: str,
        days: int,
        focus_topics: list[str],
        goal: str = "Exam & Lab Readiness",
    ) -> dict[str, Any]:
        """Save a structured study plan for the active subject in session memory."""
        plan = {
            "subject": active_subject,
            "requested_subject": subject,
            "days": max(1, int(days)),
            "goal": goal,
            "focus_topics": focus_topics[:8],
        }
        st.session_state.setdefault("agent_study_plans", []).insert(0, plan)
        return {"status": "saved", "plan": plan}

    def log_viva_attempt(
        topic: str,
        score_out_of_10: float,
        feedback: str,
    )
