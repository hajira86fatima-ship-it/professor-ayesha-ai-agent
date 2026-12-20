all_pdf_paths = discover_pdfs()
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
                st.markdown("---")all_pdf_paths = discover_pdfs()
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
