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
        [data-baseweb="popover"] li,
        [data-baseweb="popover"] div {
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
    ) -> dict[str, Any]:
        """Record a student's viva evaluation score for the active subject."""
        entry = {
            "subject": active_subject,
            "topic": topic,
            "score_out_of_10": round(max(0.0, min(10.0, float(score_out_of_10))), 1),
            "feedback": feedback,
        }
        st.session_state.setdefault("agent_viva_logs", []).insert(0, entry)
        return {"status": "logged", "entry": entry}

    def record_quiz_result(
        score: int,
        total: int,
        weak_topics: list[str],
    ) -> dict[str, Any]:
        """Record a practice quiz outcome for the active subject."""
        record = {
            "subject": active_subject,
            "score": int(score),
            "total": max(1, int(total)),
            "weak_topics": weak_topics[:6],
        }
        st.session_state.setdefault("agent_quiz_logs", []).insert(0, record)
        return {"status": "recorded", "record": record}

    def search_web_for_out_of_syllabus(query: str) -> dict[str, Any]:
        """Search Google for out-of-syllabus questions not covered in the uploaded subject PDFs."""
        search_errors = []
        for m_name in MODEL_CANDIDATES:
            try:
                search_res = client.models.generate_content(
                    model=m_name,
                    contents=(
                        f"Answer this out-of-syllabus academic question clearly in English "
                        f"using up-to-date Google Search information:\n{query}"
                    ),
                    config=types.GenerateContentConfig(
                        tools=[types.Tool(google_search=types.GoogleSearch())],
                        temperature=0.2,
                    ),
                )
                return {
                    "status": "ok",
                    "source": "Google Search (Out-of-Syllabus)",
                    "answer": search_res.text or "No web result found.",
                }
            except Exception as err:
                search_errors.append(f"{m_name}: {err}")
        return {
            "status": "error",
            "message": " | ".join(search_errors),
        }

    registry = {
        "lookup_syllabus_coverage": lookup_syllabus_coverage,
        "save_study_plan": save_study_plan,
        "log_viva_attempt": log_viva_attempt,
        "record_quiz_result": record_quiz_result,
        "search_web_for_out_of_syllabus": search_web_for_out_of_syllabus,
    }
    declarations = [
        lookup_syllabus_coverage,
        save_study_plan,
        log_viva_attempt,
        record_quiz_result,
        search_web_for_out_of_syllabus,
    ]
    return declarations, registry


def build_system_instruction(subject: str, mode: str, has_subject_pdfs: bool) -> str:
    grounding_rule = (
        f"First search ONLY the uploaded {subject} PDF files provided in this request. "
        f"Never mix in syllabus topics from other subjects. If the student's question is clearly "
        f"out of syllabus or not covered in the {subject} PDFs, call `search_web_for_out_of_syllabus` "
        f"to fetch the answer via Google Search and clearly label it as [From Google Search — Out of Syllabus]."
        if has_subject_pdfs
        else (
            f"No dedicated {subject} PDF was matched for this subject. For any question requiring "
            f"external knowledge, call `search_web_for_out_of_syllabus` and clearly label the response."
        )
    )
    return f"""
You are Professor Ayesha's AI Teaching Agent for {subject} (B.Tech / M.Tech Academic Portal).
Active Mode: {mode}.

STRICT RULES:
1. Subject Isolation + Out-of-Syllabus Search: {grounding_rule}
2. English-Only Output: Write EVERY response in clear, rigorous, publication-grade English suitable for B.Tech and M.Tech students. Even if the user asks in Urdu, Roman Urdu, or Hindi, reply strictly in English.
3. Agentic Tool Usage:
   - For out-of-syllabus questions not covered in the {subject} PDFs, call `search_web_for_out_of_syllabus`.
   - When the user asks for a study plan or revision schedule, call `save_study_plan`.
   - When evaluating a student's viva answer, call `log_viva_attempt`.
   - When grading a quiz or listing weak areas, call `record_quiz_result`.
   - When asked what syllabus files are available, call `lookup_syllabus_coverage`.
4. Mode Behavior:
   - Doubt Solver: Answer strictly within {subject}, referencing the exact PDF filename when available, or Google Search if out-of-syllabus.
   - Topic Summary: Provide a structured, exam-ready summary strictly for {subject}.
   - Practice Quiz: Generate MCQs and short technical questions strictly for {subject} with an answer key at the bottom.
   - Viva: Conduct an oral viva strictly for {subject} with 1-2 focused questions and concise technical evaluation.
"""


def run_agent_turn(
    contents: list[Any],
    subject: str,
    mode: str,
    matched_pdf_names: list[str],
    has_subject_pdfs: bool,
) -> tuple[str, list[str]]:
    tool_declarations, tool_registry = build_agent_tools(subject, matched_pdf_names)
    config = types.GenerateContentConfig(
        system_instruction=build_system_instruction(subject, mode, has_subject_pdfs),
        temperature=0.2,
        tools=tool_declarations,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    working_contents = list(contents)
    tool_traces: list[str] = []
    errors: list[str] = []

    for model_name in MODEL_CANDIDATES:
        try:
            loop_contents = list(working_contents)
            local_traces: list[str] = []

            for _ in range(4):
                response = client.models.generate_content(
                    model=model_name,
                    contents=loop_contents,
                    config=config,
                )

                function_calls = getattr(response, "function_calls", None) or []
                if not function_calls:
                    final_text = (response.text or "").strip()
                    if final_text:
                        return final_text, local_traces
                    break

                candidates = getattr(response, "candidates", None) or []
                if not candidates or getattr(candidates[0], "content", None) is None:
                    break
                loop_contents.append(candidates[0].content)

                response_parts: list[types.Part] = []
                for fc in function_calls:
                    fn_name = fc.name
                    fn_args = dict(fc.args or {})
                    fn = tool_registry.get(fn_name)
                    if fn is None:
                        result = {"status": "error", "message": f"Unknown tool: {fn_name}"}
                    else:
                        try:
                            result = fn(**fn_args)
                        except Exception as tool_err:
                            result = {"status": "error", "message": str(tool_err)}

                    local_traces.append(f"{fn_name}({fn_args}) -> {result.get('status', 'done')}")
                    response_parts.append(
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=fn_name,
                                response={"result": result},
                            )
                        )
                    )

                loop_contents.append(types.Content(role="user", parts=response_parts))

            return "No final text response was generated.", local_traces
        except Exception as e:
            errors.append(f"{model_name}: {e}")

    return f"Agent error: {' | '.join(errors)}", tool_tracesall_pdf_paths = discover_pdfs()
avatar_path = discover_avatar()

with st.sidebar:
    st.markdown("## Professor Ayesha")
    st.caption("B.Tech & M.Tech AI Teaching Agent")
    if avatar_path:
        st.image(avatar_path, caption="Professor Ayesha", use_container_width=True)

    subject = st.selectbox("Subject", list(SUBJECT_CONFIG.keys()))
    mode = st.radio(
        "Mode",
        ["Doubt Solver", "Topic Summary", "Practice Quiz", "Viva"],
    )

    routed_paths = route_pdfs_by_subject(all_pdf_paths, subject)
    uploaded_pairs = upload_pdfs_cached(tuple(routed_paths)) if routed_paths else []
    matched_pdf_names = [fname for fname, _ in uploaded_pairs]
    uploaded_files = [f for _, f in uploaded_pairs]

    st.markdown("---")
    st.markdown(f"**Active Subject:** {subject}")
    st.markdown(f"**Matched PDFs:** {len(uploaded_pairs)}")
    if uploaded_pairs:
        with st.expander("Subject PDFs"):
            for fname in matched_pdf_names:
                st.caption(f"• {fname}")
    else:
        st.warning(f"No matched PDFs found for {subject}.")

    plans_count = len(st.session_state.get("agent_study_plans", []))
    viva_count = len(st.session_state.get("agent_viva_logs", []))
    quiz_count = len(st.session_state.get("agent_quiz_logs", []))
    st.caption(f"Agent Logs — Plans: {plans_count} | Viva: {viva_count} | Quiz: {quiz_count}")

    if st.button("Clear Chat", use_container_width=True):
        st.session_state.pop(f"qa_{subject}_{mode}", None)
        st.rerun()

cfg = SUBJECT_CONFIG[subject]
st.markdown(
    f"""
    <div style="
        background: {cfg['banner_bg']};
        color: {cfg['banner_text']};
        padding: 24px 28px;
        border-radius: 18px;
        border: 1px solid #CBD5E1;
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.05);
        margin-bottom: 16px;
    ">
        <h1 style="margin: 0 0 6px 0; font-size: 1.75rem; color: {cfg['banner_text']}; font-weight: 700;">
            Professor Ayesha's AI Teaching Agent
        </h1>
        <div style="font-size: 1.2rem; letter-spacing: 0.02em; color: {cfg['accent']}; font-weight: 700; margin-bottom: 6px;">
            {subject} — {mode} • {cfg['code']} Track
        </div>
        <p style="margin: 0; color: #334155; font-size: 0.96rem;">
            {cfg['subtitle']}
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

qa_key = f"qa_{subject}_{mode}"
if qa_key not in st.session_state:
    st.session_state[qa_key] = []

if not st.session_state[qa_key]:
    st.markdown(
        """
        <div class="pa-welcome">
            <span class="pa-badge">Agentic Workspace • English Only • Google Search Fallback</span>
            <h3>Welcome to Professor Ayesha's AI Teaching Agent</h3>
            <p>
                Select <strong>Virtual Reality</strong>, <strong>Internet of Things</strong>, or
                <strong>Deep Learning</strong> from the sidebar to work within an isolated syllabus
                context. If a question is out of syllabus, the agent automatically searches Google
                and labels the answer—all responses are delivered in clear, technical English.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

submitted_prompt = None
if mode == "Topic Summary" and not st.session_state[qa_key]:
    if st.button(f"Generate {subject} Topic Summary", type="primary"):
        submitted_prompt = f"Provide a concise, structured topic summary for {subject}."
elif mode == "Practice Quiz" and not st.session_state[qa_key]:
    if st.button(f"Generate {subject} Practice Quiz", type="primary"):
        submitted_prompt = f"Generate 5 technical quiz questions with answers for {subject}."
elif mode == "Viva" and not st.session_state[qa_key]:
    if st.button(f"Start {subject} Viva Session", type="primary"):
        submitted_prompt = f"Start a {subject} viva session with 2 core conceptual questions."

with st.form(key=f"ask_form_{subject}_{mode}", clear_on_submit=True):
    question_text = st.text_area(
        f"Ask a {subject} question (responses are in English)",
        height=95,
        placeholder=f"Type your {subject} question, out-of-syllabus query, study plan, or viva answer...",
    )
    ask_submitted = st.form_submit_button("Ask Question", type="primary")

if ask_submitted and question_text.strip():
    submitted_prompt = question_text.strip()

if submitted_prompt:
    contents: list[Any] = [*uploaded_files]
    for item in reversed(st.session_state[qa_key][-4:]):
        contents.append(f"Question: {item['question']}\nAnswer: {item['answer']}")
    contents.append(submitted_prompt)

    with st.spinner(f"Agent running for {subject} ({mode})..."):
        reply, traces = run_agent_turn(
            contents=contents,
            subject=subject,
            mode=mode,
            matched_pdf_names=matched_pdf_names,
            has_subject_pdfs=bool(uploaded_files),
        )

    st.session_state[qa_key].insert(
        0,
        {
            "question": submitted_prompt,
            "answer": reply,
            "traces": traces,
        },
    )

qa_list = st.session_state[qa_key]
if qa_list:
    latest = qa_list[0]
    st.markdown(
        f"""
        <div class="pa-qa-card">
            <div class="pa-q-label">Latest Question</div>
            <div class="pa-q-text">{latest['question']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.chat_message("assistant"):
        st.markdown(latest["answer"])
        if latest.get("traces"):
            with st.expander("Agent Tool Execution Trace"):
                for t in latest["traces"]:
                    st.caption(f"• {t}")

    if len(qa_list) > 1:
        with st.expander(f"Previous Q&A History ({len(qa_list) - 1})"):
            for i, item in enumerate(qa_list[1:], start=2):
                st.markdown(f"**Q{i}:** {item['question']}")
                st.markdown(item["answer"])
                st.markdown("---")
