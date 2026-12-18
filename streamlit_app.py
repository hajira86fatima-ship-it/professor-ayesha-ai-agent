from pathlib import Path
import streamlit as st
from google import genai
from google.genai import types
from pypdf import PdfReader
import time


def ask_gemini(client, contents, system_prompt):
    for attempt in range(4):
        try:
            return client.models.generate_content(
                model="gemini-3.8-flash",
                contents=contents,
                config=types.GenerateContentConfig(system_instruction=system_prompt),
            )
        except Exception:
            time.sleep(5)
    return None  
    
st.set_page_config(
    page_title="Professor Ayesha's Assistant",
    page_icon="🎓",
    layout="wide",
)

st.title("🎓 Professor Ayesha's Assistant")
st.caption("Multi-Subject AI Teaching Assistant — Virtual Reality, Internet of Things & Deep Learning")
api_key = st.secrets.get("GEMINI_API_KEY","").strip()
if not api_key:
     st.error("GEMINI_API_KEY    missing in Streamlit secrets.")                      
     st.stop()

client = genai.Client(api_key=api_key)

SUBJECT_KEYWORDS = {
    "Virtual Reality (B.Tech)": ["virtual reality", "vr", "immersion", "presence", "hmd", "headset", "3d"],
    "Internet of Things (B.Tech)": ["internet of things", "iot", "sensor", "actuator", "mqtt", "edge", "smart"],
    "Deep Learning (M.Tech)": ["deep learning", "neural", "backpropagation", "cnn", "rnn", "transformer", "gradient"],
}


@st.cache_data(show_spinner=False)
def load_repo_pdfs() -> list[tuple[str, int, str]]:
    chunks: list[tuple[str, int, str]] = []
    for pdf_path in sorted(Path(".").rglob("*.pdf")):
        reader = PdfReader(str(pdf_path))
        for page_num, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                chunks.append((pdf_path.name, page_num, text))
    return chunks


def retrieve_pdf_context(
    chunks: list[tuple[str, int, str]], subject: str, query: str, top_k: int = 4
) -> str:
    if not chunks:
        return ""

    subj_words = SUBJECT_KEYWORDS.get(subject, [])
    filtered = [
        c for c in chunks
        if any(w in c[0].lower() or w in c[2].lower() for w in subj_words)
    ]
    pool = filtered if filtered else chunks

    q_words = [w.lower() for w in query.split() if len(w) > 2]
    scored = []
    for fname, page_num, text in pool:
        low = text.lower()
        score = sum(low.count(w) for w in q_words)
        scored.append((score, fname, page_num, text))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [item for item in scored[:top_k] if item[0] > 0]
    if not top:
        top = scored[:2]

    return "\n\n---\n\n".join(
        f"[{fname} — Page {page_num}]\n{text[:2500]}" for _, fname, page_num, text in top
    )


repo_pdfs = load_repo_pdfs()

with st.sidebar:
    st.header("📚 Course Settings")
    subject = st.selectbox(
        "Select Subject",
        [
            "Virtual Reality (B.Tech)",
            "Internet of Things (B.Tech)",
            "Deep Learning (M.Tech)",
        ],
    )
    mode = st.radio(
        "Learning Mode",
        ["Doubt Solver", "Topic Summary", "Practice Quiz"],
    )
    st.divider()
    pdf_names = sorted({item[0] for item in repo_pdfs})
    if pdf_names:
        st.success(f"Connected PDFs ({len(pdf_names)}): {', '.join(pdf_names)}")
    else:
        st.warning("Repo mein koi .pdf file nahi mili. GitHub root mein PDFs upload karein.")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Assalamu Alaikum! I am **Professor Ayesha's Assistant**. Choose a subject and mode from the sidebar and ask your question.",
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Apna sawaal yahan likhein...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    context = retrieve_pdf_context(repo_pdfs, subject, prompt)

    system_prompt = f"""
You are Professor Ayesha, a clear, patient, and encouraging teaching assistant for {subject}.
Current mode: {mode}.
- Explain step by step using simple analogies before technical details.
- Use the provided syllabus PDF excerpts and cite exact file names and Page numbers like [file.pdf — Page X].
- If a question is unrelated to studies, politely guide the student back to {subject}.
- End with one short practice question.

Syllabus PDF Excerpts:
{context if context else "No matching PDF text found; answer clearly using standard course concepts."}
"""

    contents = []                       
    for m in st.session_state.messages[:-1]:
        role = "user" if m["role"] == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part.from_text(text=m["content"])])
        )
    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
    )    
    with st.spinner("Professor Ayesha notes check kar rahi hain..."):
    
        if response is None:
            reply = "Google ka server abhi busy hai. Thodi der baad dobara try karo."
        else:
            reply = response.text or "Maaf kijiye, main abhi jawab nahi de paayi."
     response = ask_gemini(client, contents, system_prompt)
        
  
st.session_state.messages.append({"role": "assistant", "content": reply})
 with st.chat_message("assistant"):
     st.markdown(reply)
