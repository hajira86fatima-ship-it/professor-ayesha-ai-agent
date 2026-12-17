import streamlit as st

st.set_page_config(
    page_title="Professor Ayesha's Assistant",
    page_icon="🎓",
    layout="wide"
)

st.title("🎓 Professor Ayesha's Assistant")
st.caption("Multi-Subject AI Teaching Assistant — Virtual Reality, Internet of Things & Deep Learning")

with st.sidebar:
    st.header("📚 Course Settings")
    subject = st.selectbox(
        "Select Subject",
        [
            "Virtual Reality (B.Tech)",
            "Internet of Things (B.Tech)",
            "Deep Learning (M.Tech)"
        ]
    )
    mode = st.radio(
        "Learning Mode",
        ["Doubt Solver", "Topic Summary", "Practice Quiz"]
    )
    st.divider()
    st.info("Tip: Add your API key in Streamlit Secrets when connecting live RAG/LLM.")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Assalamu Alaikum! I am **Professor Ayesha's Assistant**. Choose a subject and mode from the sidebar and ask your question."
        }
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Apna sawaal ya topic yahan likhein...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    reply = (
        f"**Subject:** {subject} | **Mode:** {mode}\n\n"
        f"You asked about: *{prompt}*\n\n"
        f"Your Streamlit app is live and connected! Next, we can connect your PDF/RAG knowledge base "
        f"and API key so answers include exact module notes, formulas, and page citations."
    )
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)
