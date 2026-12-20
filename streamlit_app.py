import glob
import os
import re
import time
from typing import Any
import streamlit as st
import streamlit.components.v1 as components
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

PREFERRED_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3-flash-lite",
    "gemini-3.0-flash-lite",
]


@st.cache_resource(ttl=3600)
def get_model_candidates() -> list[str]:
    available: list[str] = []
    try:
        for m in client.models.list():
            name = (getattr(m, "name", "") or "").replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            if name and (not actions or "generateContent" in actions):
                available.append(name)
    except Exception:
        pass

    ordered = [m for m in PREFERRED_MODELS if m in available]
    flash_3 = [
        m
        for m in available
        if ("3.5" in m or m.startswith("gemini-3"))
        and "flash" in m
        and m != "gemini-3-flash"
        and m not in ordered
    ]
    return (ordered + flash_3[:3]) or ["gemini-3.5-flash-lite"]


MODEL_CANDIDATES = get_model_candidates()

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
        .pa-avatar-frame img {
            border-radius: 16px;
            border: 2px solid #CBD5E1;
            box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08);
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


def discover_avatar() -> str | None:
    preferred_names = ["professor_ayesha", "ayesha", "avatar", "profile", "teacher"]
    roots = [d for d in ["assets", "images", "static", "."] if os.path.isdir(d)]
    candidates: list[str] = []
    for r in roots:
        for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif"):
            for p in glob.glob(os.path.join(r, ext)):
                low = os.path.basename(p).lower()
                if "banner" in low or "bg" in low or "syllabus" in low:
                    continue
                candidates.append(p)
    for pref in preferred_names:
        for p in candidates:
            if pref in os.path.basename(p).lower():
                return p
    return sorted(candidates)[0] if candidates else None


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


def render_answer_with_diagrams(answer: str, accent: str = "#0F766E") -> None:
    dot_blocks = re.findall(r"```(?:dot|graphviz)\s*(.*?)```", answer, flags=re.S | re.I)
    mermaid_blocks = re.findall(r"```mermaid\s*(.*?)```", answer, flags=re.S | re.I)

    cleaned = re.sub(
        r"```(?:dot|graphviz|mermaid)\s*.*?```",
        "",
        answer,
        flags=re.S | re.I,
    ).strip()

    # Strip crude ASCII box-drawing blocks if a visual chart is present
    if dot_blocks or mermaid_blocks:
        cleaned = re.sub(r"```(?:ascii|text)?\s*\n?[+\-|]{3,}.*?```", "", cleaned, flags=re.S).strip()

    if cleaned:
        st.markdown(cleaned)

    for idx, dot_code in enumerate(dot_blocks):
        code = dot_code.strip()
        try:
            st.graphviz_chart(code, use_container_width=True)
        except Exception:
            st.code(code, language="dot")

    for m_code in mermaid_blocks:
        html = f"""
        <div style="background:#FFFFFF; padding:12px; border-radius:12px; border:1px solid #CBD5E1;">
            <div class="mermaid">{m_code.strip()}</div>
        </div>
        <script type="module">
          import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
          mermaid.initialize({{
            startOnLoad: true,
            theme: 'base',
            themeVariables: {{ primaryColor: '#E0F2FE', primaryBorderColor: '{accent}', lineColor: '#334155' }}
          }});
        </script>
        """
        components.html(html, height=360, scrolling=True)


def build_agent_tools(active_subject: str, pdf_names: list[str]):
    def lookup_syllabus_coverage(subject: str) -> dict[str, Any]:
        if subject != active_subject:
            return {"status": "blocked", "reason": f"Active subject is {active_subject}."}
        return {"status": "ok", "subject": active_subject, "pdfs": pdf_names}

    def save_study_plan(days: int, focus_topics: list[str], goal: str = "Exam Readiness") -> dict[str, Any]:
        plan = {
            "subject": active_subject,
            "days": max(1, int(days)),
            "goal": goal,
            "topics": focus_topics[:8],
        }
        st.session_state.setdefault("agent_plans", []).insert(0, plan)
        return {"status": "saved", "plan": plan}

    def log_viva_attempt(topic: str, score_out_of_10: float, feedback: str) -> dict[str, Any]:
        entry = {
            "subject": active_subject,
            "topic": topic,
            "score": round(max(0.0, min(10.0, float(score_out_of_10))), 1),
            "feedback": feedback,
        }
        st.session_state.setdefault("agent_vivas", []).insert(0, entry)
        return {"status": "logged", "entry": entry}

    def record_quiz_result(score: int, total: int, weak_topics: list[str]) -> dict[str, Any]:
        rec = {
            "subject": active_subject,
            "score": int(score),
            "total": max(1, int(total)),
            "weak_topics": weak_topics[:6],
        }
        st.session_state.setdefault("agent_quizzes", []).insert(0, rec)
        return {"status": "recorded", "record": rec}

    def search_web_for_out_of_syllabus(query: str) -> dict[str, Any]:
        for m in MODEL_CANDIDATES:
            try:
                res = client.models.generate_content(
                    model=m,
                    contents=(
                        "Answer strictly in English ONLY (no Urdu or Hindi words) "
                        f"using Google Search:\n{query}"
                    ),
                    config=types.GenerateContentConfig(
                        tools=[types.Tool(google_search=types.GoogleSearch())],
                        temperature=0.2,
                    ),
                )
                if res.text:
                    return {"status": "ok", "answer": res.text.strip()}
            except Exception:
                continue
        return {"status": "error", "answer": "Google Search fallback unavailable."}

    registry = {
        "lookup_syllabus_coverage": lookup_syllabus_coverage,
        "save_study_plan": save_study_plan,
        "log_viva_attempt": log_viva_attempt,
        "record_quiz_result": record_quiz_result,
        "search_web_for_out_of_syllabus": search_web_for_out_of_syllabus,
    }
    return list(registry.values()), registry


def run_agent(
    contents: list[Any],
    user_q: str,
    subject: str,
    mode: str,
    pdf_names: list[str],
) -> tuple[str, list[str]]:
    decls, registry = build_agent_tools(subject, pdf_names)
    sys_inst = (
        f"You are Professor Ayesha's AI Teaching Agent for {subject} (Mode: {mode}). "
        f"Matched PDFs: {', '.join(pdf_names) if pdf_names else 'None'}. "
        "STRICT RULES: "
        "1) Reply strictly in English ONLY — never use Urdu or Hindi words. "
        f"2) Keep all answers strictly isolated to {subject}; never merge topics from other subjects. "
        "3) Ground answers in the uploaded subject PDFs first. "
        "4) Whenever a diagram, architecture, layered model, or flowchart is requested, NEVER draw ASCII boxes (+---+, |, ASCII art). "
        "Instead, provide a clean Graphviz DOT block (```dot ... ```) with styled boxes, fill colors, rankdir=TB, and clear arrows so Streamlit renders a real visual diagram. "
        "5) For out-of-syllabus questions or missing PDFs, call search_web_for_out_of_syllabus and label [From Google Search — Out of Syllabus]. "
        "6) In Agent Mode, call save_study_plan, log_viva_attempt, record_quiz_result, or lookup_syllabus_coverage when relevant."
    )
    cfg = types.GenerateContentConfig(
        system_instruction=sys_inst,
        temperature=0.2,
        tools=decls,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    last_err = "No response."
    for m in MODEL_CANDIDATES:
        try:
            loop_contents = list(contents)
            local_traces: list[str] = []
            for _ in range(2):
                res = client.models.generate_content(model=m, contents=loop_contents, config=cfg)
                calls = getattr(res, "function_calls", None) or []
                if not calls:
                    txt = (res.text or "").strip()
                    if txt:
                        return txt, local_traces
                    break
                cands = getattr(res, "candidates", None) or []
                if not cands or getattr(cands[0], "content", None) is None:
                    break
                loop_contents.append(cands[0].content)
                parts = []
                for fc in calls:
                    fn = registry.get(fc.name)
                    out = fn(**dict(fc.args or {})) if fn else {"status": "error"}
                    local_traces.append(f"{fc.name} -> {out.get('status', 'done')}")
                    parts.append(
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=fc.name,
                                response={"result": out},
                            )
                        )
                    )
                loop_contents.append(types.Content(role="user", parts=parts))
        except Exception as e:
            last_err = str(e)

    web_fallback = registry["search_web_for_out_of_syllabus"](user_q).get("answer", "")
    return (
        f"Model error: {last_err}\n\n**[From Google Search — Out of Syllabus]**\n\n{web_fallback}",
        ["search_web_for_out_of_syllabus -> fallback"],
    )


avatar_path = discover_avatar()

with st.sidebar:
    st.title("Professor Ayesha")
    st.caption("B.Tech & M.Tech AI Teaching Agent")
    if avatar_path:
        st.markdown('<div class="pa-avatar-frame">', unsafe_allow_html=True)
        st.image(avatar_path, caption="Professor Ayesha", use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    subject = st.selectbox("Subject", list(SUBJECT_CONFIG.keys()))
    mode = st.radio(
        "Mode",
        ["Agent Mode", "Doubt Solver", "Topic Summary", "Practice Quiz", "Viva"],
    )

    matched_paths = route_pdfs(discover_pdfs(), subject)
    uploaded_pairs = upload_pdfs_cached(tuple(matched_paths)) if matched_paths else []
    pdf_names = [n for n, _ in uploaded_pairs]
    pdf_files = [f for _, f in uploaded_pairs]

    st.markdown("---")
    st.caption(f"Active Models: {', '.join(MODEL_CANDIDATES)}")
    st.caption(f"Matched PDFs: {len(pdf_names)}")
    for n in pdf_names:
        st.write(f"• {n}")

    plans = st.session_state.get("agent_plans", [])
    vivas = st.session_state.get("agent_vivas", [])
    quizzes = st.session_state.get("agent_quizzes", [])
    st.caption(f"Logs — Plans: {len(plans)} | Viva: {len(vivas)} | Quiz: {len(quizzes)}")

    if plans or vivas or quizzes:
        with st.expander("Agent Logs"):
            for p in plans[:3]:
                st.caption(f"Plan ({p['subject']}): {p['days']}d — {', '.join(p['topics'])}")
            for v in vivas[:3]:
                st.caption(f"Viva ({v['subject']}): {v['topic']} ({v['score']}/10)")
            for q in quizzes[:3]:
                st.caption(f"Quiz ({q['subject']}): {q['score']}/{q['total']}")

    if st.button("Clear Chat", use_container_width=True):
        st.session_state.pop(f"chat_{subject}_{mode}", None)
        st.rerun()

cfg = SUBJECT_CONFIG[subject]
hero_left, hero_right = st.columns([5, 1] if avatar_path else [1, 0.01])
with hero_left:
    st.markdown(
        f"""
        <div style="background:{cfg['bg']}; padding:22px 26px; border-radius:18px; border:1px solid #CBD5E1; margin-bottom:16px;">
            <h2 style="margin:0; color:#0F172A;">Professor Ayesha's AI Teaching Agent</h2>
            <p style="margin:6px 0 0 0; color:{cfg['accent']}; font-weight:700;">
                {subject} — {mode} • {cfg['code']} Track • English Only + Agent Tools + Visual Diagrams
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
if avatar_path:
    with hero_right:
        st.markdown('<div class="pa-avatar-frame">', unsafe_allow_html=True)
        st.image(avatar_path, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

state_key = f"chat_{subject}_{mode}"
st.session_state.setdefault(state_key, [])

for idx, (q, a, traces) in enumerate(st.session_state[state_key]):
    st.markdown(f"**Q:** {q}")
    render_answer_with_diagrams(a, accent=cfg["accent"])

    btn_key = f"diag_{subject}_{mode}_{idx}"
    toggle_key = f"show_diag_{btn_key}"
    if st.button("Show PDF Diagram", key=btn_key):
        st.session_state[toggle_key] = not st.session_state.get(toggle_key, False)

    if st.session_state.get(toggle_key):
        if matched_paths:
            sel_pdf = st.selectbox(
                "PDF",
                matched_paths,
                format_func=os.path.basename,
                key=f"pdf_{btn_key}",
            )
            page_no = st.number_input(
                "Page",
                min_value=1,
                value=1,
                step=1,
                key=f"pg_{btn_key}",
            )
            try:
                import pypdfium2 as pdfium

                doc = pdfium.PdfDocument(sel_pdf)
                page_idx = max(0, min(len(doc) - 1, int(page_no) - 1))
                img = doc[page_idx].render(scale=1.0).to_pil()
                st.image(
                    img,
                    caption=f"{os.path.basename(sel_pdf)} — Page {page_idx + 1} of {len(doc)}",
                    use_container_width=True,
                )
            except Exception:
                st.caption("Add `pypdfium2` to `requirements.txt` to view PDF page images.")
        else:
            st.caption("No PDFs found for this subject.")

    if traces:
        with st.expander("Agent Tool Trace"):
            for t in traces:
                st.caption(f"• {t}")
    st.divider()

with st.form(key=f"ask_form_{subject}_{mode}", clear_on_submit=True):
    q_col1, q_col2 = st.columns([4, 1])
    with q_col1:
        typed_q = st.text_input(
            "Ask your question",
            placeholder=f"Ask a {subject} question or Agent Mode task (English only)...",
            label_visibility="collapsed",
        )
    with q_col2:
        ask_clicked = st.form_submit_button("Ask Question", type="primary", use_container_width=True)

if ask_clicked and typed_q.strip():
    final_prompt = typed_q.strip()
    contents: list[Any] = [*pdf_files[:2], final_prompt]
    with st.spinner(f"Agent running for {subject} ({mode})..."):
        answer, traces = run_agent(contents, final_prompt, subject, mode, pdf_names)
    st.session_state[state_key].insert(0, (final_prompt, answer, traces))
    st.rerun()
