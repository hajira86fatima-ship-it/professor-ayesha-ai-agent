import os
from pathlib import Path
import streamlit as st
from google import genai
from google.genai import types

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

st.set_page_config(
    page_title="Professor Ayesha's Assistant",
    page_icon="🎓",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.2rem; max-width: 920px; }
    .hero-card {
      background: linear-gradient(135deg, #0f172a 0%, #0f766e 100%);
      color: #ffffff;
      padding: 18px 20px;
      border-radius: 16px;
      margin-bottom: 14px;
      box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12);
    }
    .hero-card h1 { font-size: 1.45rem; margin: 0 0 8px 0; line-height: 1.2; font-weight: 700; }
    .pill {
      display: inline-block;
      background: rgba(255, 255, 255, 0.16);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 0.8rem;
      margin-right: 6px;
    }
    [data-testid="stChatMessage"] {
      border-radius: 14px;
      padding: 10px 14px;
      border: 1px solid rgba(15, 118, 110, 0.22);
      background-color: #f8fafc;
      margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

HERO_HTML = """
<div class="hero-card">
  <h1>Professor Ayesha's AI Teaching Assistant</h1>
  <span class="pill">Subject: Virtual Reality, IoT &amp; Deep Learning</span>
  <span class="pill">RAG + Viva Examiner + Search</span>
</div>
"""

img_path = Path("Professor Ayesha's AI Learning Dashboard.png")
if img_path.exists():
    col_img, col_txt = st.columns([1, 5], vertical_alignment="center")
    with col_img:
        st.image(str(img_path), width=96)
    with col_txt:
        st.markdown(HERO_HTML, unsafe_allow_html=True)
else:
    st.markdown(HERO_HTML, unsafe_allow_html=True)

SUBJECT_PROMPTS = {
    "Virtual Reality": (
        "You are Professor Ayesha, a clear and encouraging university teaching assistant "
        "specializing in Virtual Reality (VR). Explain concepts with structured headings, "
        "examples, and references to the uploaded syllabus notes when available."
    ),
    "Internet of Things": (
        "You are Professor Ayesha, a clear and encouraging university teaching assistant "
        "specializing in Internet of Things (IoT). Explain sensors, protocols, edge devices, "
        "and architectures clearly, grounding answers in the uploaded syllabus notes when available."
    ),
    "Deep Learning": (
        "You are Professor Ayesha, a clear and encouraging university teaching assistant "
        "specializing in Deep Learning. Explain neural networks, training, regularization, "
        "and evaluation clearly, grounding answers in the uploaded syllabus notes when available."
    ),
}


def get_gemini_api_key() -> str:
    if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
        return str(st.secrets["GEMINI_API_KEY"]).strip()
    if st.session_state.get("user_api_key"):
        return str(st.session_state["user_api_key"]).strip()
    return os.environ.get("GEMINI_API_KEY", "").strip()


@st.cache_data(show_spinner=False)
def load_repo_syllabus_text() -> tuple[str, list[str]]:
    if PdfReader is None:
        return "", []
    chunks = []
    names = []
    seen = set()

    for folder in (Path("syllabus"), Path(".")):
        if not folder.exists():
            continue
        for pdf_path in sorted(folder.glob("*.pdf")):
            resolved = pdf_path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            names.append(str(pdf_path))
            try:
                reader = PdfReader(str(pdf_path))
                pages = [
                    f"[Page {i}] {(p.extract_text() or '').strip()}"
                    for i, p in enumerate(reader.pages, start=1)
                    if (p.extract_text() or "").strip()
                ]
                if pages:
                    chunks.append(f"### Syllabus: {pdf_path.name}\n" + "\n".join(pages))
            except Exception as exc:
                chunks.append(f"### Syllabus: {pdf_path.name}\n(Could not read PDF: {exc})")
    return "\n\n".join(chunks)[:24000], names


def extract_pdf_text(uploaded_files) -> str:
    parts = []
    repo_text, _ = load_repo_syllabus_text()
    if repo_text:
        parts.append(repo_text)

    if uploaded_files and PdfReader is not None:
        for file in uploaded_files:
            try:
                reader = PdfReader(file)
                pages = [
                    f"[Page {i}] {(p.extract_text() or '').strip()}"
                    for i, p in enumerate(reader.pages, start=1)
                    if (p.extract_text() or "").strip()
                ]
                if pages:
                    parts.append(f"### Uploaded Syllabus: {file.name}\n" + "\n".join(pages))
            except Exception as exc:
                parts.append(f"### Uploaded Syllabus: {file.name}\n(Could not read PDF: {exc})")

    return "\n\n".join(parts)[:24000]


def ask_gemini(client: genai.Client, contents, system_prompt: str):
    models_to_try = ["gemini-3.5-flash-lite", "gemini-3-flash", "gemini-2.5-flash"]
    last_error = None

    for model_name in models_to_try:
        for use_search in (True, False):
            try:
                config = types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.4,
                    tools=[types.Tool(google_search=types.GoogleSearch())] if use_search else None,
                )
                return client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=config,
                )
            except Exception as exc:
                last_error = f"{model_name} (search={use_search}): {exc}"
                continue
    return last_error


def build_system_prompt(subject: str, mode: str, syllabus_text: str) -> str:
    base = SUBJECT_PROMPTS.get(subject, SUBJECT_PROMPTS["Deep Learning"])
    mode_instructions = {
        "Doubt Solver": "Answer the student's question directly, step by step, and check for common misconceptions.",
        "Topic Summary": "Provide a concise exam-ready summary with key terms, formulas/components, and bullet points.",
        "Practice Quiz": "Generate 5 practice questions (MCQs + short answer) with an answer key at the bottom.",
        "Viva Examiner": (
            "Act as a university viva examiner. Ask focused oral exam questions, evaluate the student's "
            "answer out of 10, highlight gaps, and ask one follow-up question."
        ),
    }.get(mode, "Answer clearly and concisely.")

    prompt = (
        f"{base}\nCurrent mode: {mode}. {mode_instructions}\n"
        "Rule for out-of-syllabus questions: First check the uploaded syllabus material. "
        "If the answer is in the syllabus, ground it there with page/file references. "
        "If it is NOT in the syllabus, explicitly start with 'Note: Not in uploaded syllabus — answering from general/web knowledge.' "
        "and then provide a clear, accurate answer."
    )
    if syllabus_text:
        prompt += f"\n\nUploaded syllabus material:\n{syllabus_text}"
    return prompt


if "messages" not in st.session_state:
    st.session_state.messages = []
if "user_api_key" not in st.session_state:
    st.session_state.user_api_key = ""
if "viva_question" not in st.session_state:
    st.session_state.viva_question = ""

with st.sidebar:
    st.title("🎓 Professor Ayesha")
    subject = st.selectbox(
        "Subject",
        ["Virtual Reality", "Internet of Things", "Deep Learning"],
    )
    mode = st.radio(
        "Study Mode",
        ["Doubt Solver", "Topic Summary", "Practice Quiz", "Viva Examiner"],
    )

    api_key_input = st.text_input(
        "Gemini API Key (optional if set in Secrets)",
        type="password",
        value=st.session_state.user_api_key,
    )
    if api_key_input != st.session_state.user_api_key:
        st.session_state.user_api_key = api_key_input

    _, repo_pdf_names = load_repo_syllabus_text()
    if repo_pdf_names:
        st.caption("Repo PDFs loaded: " + ", ".join(repo_pdf_names))
    else:
        st.caption("Repo PDFs: none in syllabus/ or root")

    uploaded_pdfs = st.file_uploader(
        "Upload Syllabus PDFs",
        type=["pdf"],
        accept_multiple_files=True,
    )

    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.session_state.viva_question = ""
        st.rerun()

st.caption(f"Subject: **{subject}** | Mode: **{mode}**")

api_key = get_gemini_api_key()
syllabus_text = extract_pdf_text(uploaded_pdfs)
system_prompt = build_system_prompt(subject, mode, syllabus_text)

if not api_key:
    st.warning("Please add `GEMINI_API_KEY` in Streamlit Secrets or enter it in the sidebar.")
    st.stop()

client = genai.Client(api_key=api_key)

if mode == "Viva Examiner":
    st.subheader("Viva Examiner Agent")
    viva_topic = st.text_input("Viva focus area", value=subject)

    if st.button("Ask Viva Question"):
        q_prompt = (
            f"Ask ONE challenging university viva question for {subject} "
            f"(topic: {viva_topic}), grounded in the syllabus if available."
        )
        with st.spinner("Examiner is framing a question..."):
            res = ask_gemini(client, q_prompt, system_prompt)
            if isinstance(res, str):
                st.error(f"API/Model error: `{res}`")
            else:
                st.session_state.viva_question = res.text or ""

    if st.session_state.viva_question:
        st.info(st.session_state.viva_question)
        student_ans = st.text_area("Your viva answer", height=120)
        if st.button("Evaluate Answer") and student_ans.strip():
            eval_prompt = (
                f"Question: {st.session_state.viva_question}\n"
                f"Student Answer: {student_ans.strip()}\n"
                "Grade out of 10, mention missing syllabus points, and ask one follow-up."
            )
            with st.spinner("Evaluating..."):
                res = ask_gemini(client, eval_prompt, system_prompt)
                if isinstance(res, str):
                    st.error(f"API/Model error: `{res}`")
                else:
                    st.markdown(res.text or "No evaluation returned.")
else:
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Apna sawaal ya topic yahan likhiye...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        contents = []
        for m in st.session_state.messages[:-1]:
            role = "user" if m["role"] == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=m["content"])],
                )
            )
        contents.append(
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=prompt)],
            )
        )

        with st.spinner("Professor Ayesha notes check kar rahi hain..."):
            response = ask_gemini(client, contents, system_prompt)
            if response is None:
                reply = "Google ka server abhi busy hai. Thodi der baad dobara try karo."
            elif isinstance(response, str):
                reply = f"API/Model error: `{response}`"
            else:
                reply = response.text or "Maaf kijiye, main abhi jawab nahi de paayi."

        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)
