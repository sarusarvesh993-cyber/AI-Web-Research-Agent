import streamlit as st
from agent import run_research_agent


# -----------------------------
# Page configuration
# -----------------------------
st.set_page_config(
    page_title="AI Web Research Agent",
    page_icon="🧠",
    layout="wide"
)


# -----------------------------
# Custom CSS
# -----------------------------
st.markdown(
    """
    <style>
    .main {
        background-color: #f0fdfa;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .hero-box {
        padding: 2rem;
        border-radius: 20px;
        background: linear-gradient(135deg, #ccfbf1 0%, #ecfeff 45%, #f8fafc 100%);
        border: 1px solid #99f6e4;
        margin-bottom: 1.5rem;
        box-shadow: 0 8px 24px rgba(15, 118, 110, 0.08);
    }

    .hero-title {
        font-size: 2.6rem;
        font-weight: 800;
        color: #0f172a;
        margin-bottom: 0.3rem;
    }

    .hero-subtitle {
        font-size: 1.05rem;
        color: #334155;
        line-height: 1.6;
    }

    .metric-card {
        padding: 1rem;
        border-radius: 16px;
        background-color: #ffffff;
        border: 1px solid #ccfbf1;
        box-shadow: 0 2px 8px rgba(15, 118, 110, 0.08);
        text-align: center;
    }

    .metric-title {
        font-size: 0.85rem;
        color: #64748b;
        margin-bottom: 0.25rem;
    }

    .metric-value {
        font-size: 1.2rem;
        font-weight: 800;
        color: #0f766e;
    }

    .section-card {
        padding: 1.4rem;
        border-radius: 18px;
        background-color: #ffffff;
        border: 1px solid #ccfbf1;
        box-shadow: 0 2px 10px rgba(15, 118, 110, 0.08);
        margin-bottom: 1rem;
    }

    .activity-card {
        padding: 0.85rem 1rem;
        border-radius: 14px;
        background-color: #f0fdfa;
        border-left: 5px solid #0d9488;
        margin-bottom: 0.7rem;
        font-size: 0.96rem;
        color: #134e4a;
        box-shadow: 0 1px 4px rgba(15, 118, 110, 0.06);
    }

    .success-card {
        padding: 1rem;
        border-radius: 14px;
        background-color: #dcfce7;
        border: 1px solid #86efac;
        color: #166534;
        margin-top: 1rem;
        font-weight: 700;
    }

    .warning-card {
        padding: 1rem;
        border-radius: 14px;
        background-color: #fef3c7;
        border: 1px solid #fcd34d;
        color: #92400e;
        margin-top: 1rem;
    }

    .footer {
        text-align: center;
        color: #64748b;
        font-size: 0.9rem;
        padding: 2rem 0 1rem 0;
    }

    .small-muted {
        color: #64748b;
        font-size: 0.9rem;
    }

    .badge {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        margin: 0.15rem;
        border-radius: 999px;
        background-color: #ccfbf1;
        color: #115e59;
        border: 1px solid #5eead4;
        font-size: 0.82rem;
        font-weight: 700;
    }

    div.stButton > button {
        border-radius: 12px;
        font-weight: 700;
        border: 1px solid #5eead4;
        background-color: #ffffff;
        color: #0f766e;
    }

    div.stButton > button:hover {
        border: 1px solid #0d9488;
        background-color: #ecfeff;
        color: #115e59;
    }

    div.stDownloadButton > button {
        border-radius: 12px;
        font-weight: 700;
        background-color: #0f766e;
        color: white;
        border: 1px solid #0f766e;
    }

    div.stDownloadButton > button:hover {
        background-color: #115e59;
        color: white;
        border: 1px solid #115e59;
    }

    .stTextArea textarea {
        border-radius: 14px;
        border: 1px solid #99f6e4;
    }

    h1, h2, h3 {
        color: #0f172a;
    }

    a {
        color: #0f766e;
        font-weight: 600;
    }

    a:hover {
        color: #115e59;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# -----------------------------
# Session state
# -----------------------------
if "question" not in st.session_state:
    st.session_state.question = ""

if "last_report" not in st.session_state:
    st.session_state.last_report = ""


# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:
    st.title("🧠 Research Agent")

    st.markdown(
        """
        This project is an **AI Web Research Agent**.

        It searches the web, reads pages when possible, handles blocked sources,
        and generates a structured report with URLs.
        """
    )

    st.divider()

    st.subheader("How it works")

    st.markdown(
        """
        1. User asks a research question  
        2. Agent creates targeted search queries  
        3. Searches the web  
        4. Filters weak sources  
        5. Fetches readable pages  
        6. Writes a sourced report  
        """
    )

    st.divider()

    st.subheader("Tech Stack")

    st.markdown(
        """
        <span class="badge">Python</span>
        <span class="badge">Streamlit</span>
        <span class="badge">OpenRouter</span>
        <span class="badge">DuckDuckGo</span>
        <span class="badge">Trafilatura</span>
        <span class="badge">Requests</span>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.subheader("Best Demo Prompts")

    st.caption("Use these for cleaner demo results.")

    if st.button("📌 Pinecone Pricing"):
        st.session_state.question = (
            "Research Pinecone vector database pricing and summarize the plans, "
            "free tier, and limitations with sources."
        )

    if st.button("📊 Vector DB Comparison"):
        st.session_state.question = (
            "Compare ChromaDB, FAISS, and Pinecone for a small startup. "
            "Focus on pricing, hosting, ease of use, scalability, and when to choose each."
        )

    if st.button("🛠 Streamlit vs Gradio"):
        st.session_state.question = (
            "Compare Streamlit and Gradio for building AI app demos. "
            "Focus on ease of use, deployment, customization, and best use cases."
        )

    if st.button("💼 AI Jobs Research"):
        st.session_state.question = (
            "Research the AI engineer job market in India for freshers in 2026. "
            "Focus on demand trends, salary expectations, skills, competition, and challenges."
        )

    st.divider()

    st.caption("Project 2 of AI Engineer Portfolio")


# -----------------------------
# Hero section
# -----------------------------
st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">🧠 AI Web Research Agent</div>
        <div class="hero-subtitle">
            A source-first research assistant that searches the web, reads useful pages,
            handles failed sources, and generates a structured markdown report with citations.
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# -----------------------------
# Metrics row
# -----------------------------
metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

with metric_col1:
    st.markdown(
        """
        <div class="metric-card">
            <div class="metric-title">Agent Pattern</div>
            <div class="metric-value">ReAct-style</div>
        </div>
        """,
        unsafe_allow_html=True
    )

with metric_col2:
    st.markdown(
        """
        <div class="metric-card">
            <div class="metric-title">Tools</div>
            <div class="metric-value">Search + Fetch</div>
        </div>
        """,
        unsafe_allow_html=True
    )

with metric_col3:
    st.markdown(
        """
        <div class="metric-card">
            <div class="metric-title">Output</div>
            <div class="metric-value">Markdown Report</div>
        </div>
        """,
        unsafe_allow_html=True
    )

with metric_col4:
    st.markdown(
        """
        <div class="metric-card">
            <div class="metric-title">Sources</div>
            <div class="metric-value">URL Tracked</div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.write("")


# -----------------------------
# Main layout
# -----------------------------
left_col, right_col = st.columns([1.05, 0.95], gap="large")


with left_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)

    st.subheader("🔎 Research Question")

    question = st.text_area(
        "Enter your research question:",
        value=st.session_state.question,
        placeholder="Example: Research Pinecone vector database pricing and summarize the plans, free tier, and limitations with sources.",
        height=150,
        label_visibility="collapsed"
    )

    st.session_state.question = question

    max_tool_calls = st.slider(
        "Maximum tool calls",
        min_value=3,
        max_value=8,
        value=6,
        help="Higher values allow deeper research but may take longer."
    )

    st.markdown(
        """
        <div class="small-muted">
        Tip: For best results, ask specific questions and mention what you want compared or researched.
        </div>
        """,
        unsafe_allow_html=True
    )

    run_button = st.button("🚀 Run Research Agent", type="primary", use_container_width=True)

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("📌 What This Agent Does")

    st.markdown(
        """
        - Creates targeted search queries  
        - Searches the live web  
        - Filters weak/generic sources  
        - Fetches readable pages when possible  
        - Labels sources based on quality  
        - Writes a structured research report  
        - Includes a **What I Could Not Verify** section  
        """
    )

    st.markdown('</div>', unsafe_allow_html=True)


with right_col:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.subheader("🧭 Live Agent Activity")

    activity_placeholder = st.container()

    st.markdown(
        """
        <div class="small-muted">
        The activity feed shows what the agent is doing: planning, searching, reading, skipping, and writing.
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('</div>', unsafe_allow_html=True)


# -----------------------------
# Agent execution
# -----------------------------
if run_button:
    if not question.strip():
        st.warning("Please enter a research question first.")
    else:
        final_report = ""
        activity_messages = []

        with activity_placeholder:
            st.markdown(
                """
                <div class="activity-card">
                    🚦 Agent started. Preparing research workflow...
                </div>
                """,
                unsafe_allow_html=True
            )

        try:
            with st.spinner("Agent is researching... This may take a minute."):
                for event in run_research_agent(
                    question=question,
                    max_tool_calls=max_tool_calls
                ):
                    if event["type"] == "activity":
                        activity_messages.append(event["content"])

                        with activity_placeholder:
                            st.markdown(
                                f"""
                                <div class="activity-card">
                                    {event["content"]}
                                </div>
                                """,
                                unsafe_allow_html=True
                            )

                    elif event["type"] == "final":
                        final_report = event["content"]
                        st.session_state.last_report = final_report

            st.markdown(
                """
                <div class="success-card">
                    ✅ Research complete! Final report generated below.
                </div>
                """,
                unsafe_allow_html=True
            )

        except Exception as e:
            error_text = str(e)

            if "OPENROUTER_API_KEY" in error_text:
                st.error("OpenRouter API key is missing. Please check your .env file or Streamlit secrets.")

            elif "quota" in error_text.lower() or "rate" in error_text.lower():
                st.error("API rate limit or quota issue.")
                st.info("Try again later, reduce tool calls, or check your OpenRouter credits/model.")

            else:
                st.error("Something went wrong while running the agent.")
                st.exception(e)


# -----------------------------
# Final report display
# -----------------------------
if st.session_state.last_report:
    st.markdown("---")
    st.subheader("📝 Final Research Report")

    with st.container():
        st.markdown(st.session_state.last_report)

    st.download_button(
        label="⬇️ Download Report as Markdown",
        data=st.session_state.last_report,
        file_name="research_report.md",
        mime="text/markdown",
        use_container_width=True
    )


# -----------------------------
# Footer
# -----------------------------
st.markdown(
    """
    <div class="footer">
        Built by Sarvesh · Project 2 of AI Engineer Portfolio · AI Web Research Agent
    </div>
    """,
    unsafe_allow_html=True
)