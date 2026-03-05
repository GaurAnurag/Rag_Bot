import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="RAG Chat",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Professional color palette
COLORS = {
    'primary': '#2563eb',
    'primary-dark': '#1d4ed8',
    'primary-light': '#dbeafe',
    'secondary': '#64748b',
    'success': '#10b981',
    'warning': '#f59e0b',
    'error': '#ef4444',
    'background': '#f8fafc',
    'surface': '#ffffff',
    'text-primary': '#0f172a',
    'text-secondary': '#475569',
    'text-tertiary': '#94a3b8',
    'border': '#e2e8f0',
    'border-dark': '#cbd5e1',
    'user-message': '#2563eb',
    'bot-message': '#f1f5f9'
}

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

* {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}}

html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif;
    font-size: 14px;
    color: {COLORS['text-primary']};
}}

.stApp {{
    background: {COLORS['background']};
}}

/* Sidebar Styling */
section[data-testid="stSidebar"] {{
    background: {COLORS['surface']};
    border-right: 1px solid {COLORS['border']};
    box-shadow: 2px 0 8px rgba(0,0,0,0.02);
}}

section[data-testid="stSidebar"] > div {{
    padding: 24px 20px;
}}

.sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 12px;
    padding-bottom: 20px;
    border-bottom: 1px solid {COLORS['border']};
    margin-bottom: 24px;
}}

.sidebar-brand-icon {{
    width: 40px;
    height: 40px;
    background: {COLORS['primary']};
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    color: white;
}}

.sidebar-brand-text {{
    font-size: 16px;
    font-weight: 600;
    color: {COLORS['text-primary']};
    letter-spacing: -0.3px;
}}

.sidebar-brand-sub {{
    font-size: 11px;
    color: {COLORS['text-tertiary']};
    margin-top: 2px;
}}

.section-label {{
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: {COLORS['text-tertiary']};
    margin-bottom: 12px;
    margin-top: 24px;
}}

/* Status Indicators */
.status-indicator {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 500;
    margin: 8px 0;
}}

.status-success {{
    background: #d1fae5;
    color: #065f46;
}}

.status-warning {{
    background: #fed7aa;
    color: #92400e;
}}

.status-error {{
    background: #fee2e2;
    color: #991b1b;
}}

.status-dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
}}

/* Button Styling */
.stButton > button {{
    width: 100%;
    background: {COLORS['primary']} !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    padding: 8px 16px !important;
    transition: all 0.2s !important;
    box-shadow: 0 1px 3px rgba(0,0,0,0.1) !important;
}}

.stButton > button:hover {{
    background: {COLORS['primary-dark']} !important;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1) !important;
    transform: translateY(-1px);
}}

.stButton > button[kind="secondary"] {{
    background: {COLORS['bot-message']} !important;
    color: {COLORS['text-primary']} !important;
    border: 1px solid {COLORS['border']} !important;
}}

/* Main Header */
.main-header {{
    padding: 24px 32px 0 32px;
    max-width: 1000px;
    margin: 0 auto;
}}

.main-title {{
    font-size: 24px;
    font-weight: 600;
    color: {COLORS['text-primary']};
    letter-spacing: -0.5px;
}}

.main-subtitle {{
    font-size: 13px;
    color: {COLORS['text-secondary']};
    margin-top: 4px;
}}

.divider {{
    border: none;
    border-top: 1px solid {COLORS['border']};
    margin: 16px 0;
}}

/* Chat Container */
.chat-container {{
    max-width: 1000px;
    margin: 0 auto;
    padding: 0 32px;
    height: calc(100vh - 280px);
    overflow-y: auto;
    scroll-behavior: smooth;
}}

.chat-messages {{
    display: flex;
    flex-direction: column;
    gap: 16px;
    padding: 20px 0 100px 0;
}}

/* Message Styling */
.message-row {{
    display: flex;
    gap: 12px;
    align-items: flex-start;
    animation: fadeIn 0.3s ease;
}}

@keyframes fadeIn {{
    from {{
        opacity: 0;
        transform: translateY(10px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

.message-row.user {{
    flex-direction: row-reverse;
}}

.message-avatar {{
    width: 36px;
    height: 36px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 600;
    flex-shrink: 0;
    box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}}

.message-avatar.user {{
    background: {COLORS['primary-light']};
    color: {COLORS['primary']};
}}

.message-avatar.bot {{
    background: {COLORS['primary']};
    color: white;
}}

.message-content {{
    max-width: 70%;
}}

.message-bubble {{
    padding: 12px 18px;
    border-radius: 18px;
    font-size: 14px;
    line-height: 1.6;
    word-wrap: break-word;
    white-space: pre-wrap;
}}

.message-bubble.user {{
    background: {COLORS['user-message']};
    color: white;
    border-bottom-right-radius: 4px;
}}

.message-bubble.bot {{
    background: {COLORS['bot-message']};
    color: {COLORS['text-primary']};
    border-bottom-left-radius: 4px;
    border: 1px solid {COLORS['border']};
}}

.message-time {{
    font-size: 11px;
    color: {COLORS['text-tertiary']};
    margin-top: 4px;
    padding: 0 8px;
}}

.message-time.user {{
    text-align: right;
}}

/* Empty State */
.empty-state {{
    text-align: center;
    padding: 60px 20px;
    color: {COLORS['text-secondary']};
}}

.empty-icon {{
    font-size: 48px;
    margin-bottom: 16px;
    opacity: 0.7;
}}

.empty-title {{
    font-size: 18px;
    font-weight: 600;
    color: {COLORS['text-primary']};
    margin-bottom: 8px;
}}

.empty-text {{
    font-size: 14px;
    color: {COLORS['text-tertiary']};
    line-height: 1.6;
}}

/* Chat Input */
.stChatInput {{
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    padding: 20px 32px;
    background: linear-gradient(to top, {COLORS['background']} 80%, transparent);
    z-index: 100;
}}

.stChatInput > div {{
    max-width: 1000px;
    margin: 0 auto !important;
    border-radius: 12px !important;
    border: 1px solid {COLORS['border']} !important;
    background: {COLORS['surface']} !important;
    box-shadow: 0 4px 12px rgba(0,0,0,0.05) !important;
    transition: all 0.2s !important;
}}

.stChatInput > div:focus-within {{
    border-color: {COLORS['primary']} !important;
    box-shadow: 0 4px 16px rgba(37,99,235,0.15) !important;
}}

.stChatInput textarea {{
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    color: {COLORS['text-primary']} !important;
    background: transparent !important;
    padding: 12px !important;
}}

/* Typing Indicator */
.typing-indicator {{
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 0;
}}

.typing-bubble {{
    background: {COLORS['bot-message']};
    border: 1px solid {COLORS['border']};
    border-radius: 18px;
    padding: 12px 18px;
    display: flex;
    gap: 4px;
    align-items: center;
}}

.typing-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: {COLORS['text-tertiary']};
    animation: typingBounce 1.4s infinite;
}}

.typing-dot:nth-child(2) {{ animation-delay: 0.2s; }}
.typing-dot:nth-child(3) {{ animation-delay: 0.4s; }}

@keyframes typingBounce {{
    0%, 60%, 100% {{ transform: translateY(0); }}
    30% {{ transform: translateY(-8px); }}
}}

/* Clear Chat Button */
.clear-chat-btn {{
    position: fixed;
    bottom: 100px;
    right: 32px;
    z-index: 101;
    background: {COLORS['surface']} !important;
    color: {COLORS['text-secondary']} !important;
    border: 1px solid {COLORS['border']} !important;
    border-radius: 50px !important;
    padding: 8px 16px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    box-shadow: 0 2px 8px rgba(0,0,0,0.1) !important;
    cursor: pointer !important;
    transition: all 0.2s !important;
}}

.clear-chat-btn:hover {{
    background: {COLORS['error']} !important;
    color: white !important;
    border-color: {COLORS['error']} !important;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(239,68,68,0.2) !important;
}}

/* Scrollbar Styling */
::-webkit-scrollbar {{
    width: 8px;
}}

::-webkit-scrollbar-track {{
    background: {COLORS['background']};
}}

::-webkit-scrollbar-thumb {{
    background: {COLORS['border-dark']};
    border-radius: 4px;
}}

::-webkit-scrollbar-thumb:hover {{
    background: {COLORS['secondary']};
}}

/* Hide Streamlit Branding */
#MainMenu {{ visibility: hidden; }}
footer {{ visibility: hidden; }}
header {{ visibility: hidden; }}

/* Responsive Adjustments */
@media (max-width: 768px) {{
    .main-header,
    .chat-container,
    .stChatInput > div {{
        padding-left: 16px;
        padding-right: 16px;
    }}
    
    .message-content {{
        max-width: 85%;
    }}
    
    .clear-chat-btn {{
        bottom: 90px;
        right: 16px;
    }}
}}
</style>
""", unsafe_allow_html=True)

def index_exists(persist_dir: str) -> bool:
    return (
        os.path.exists(os.path.join(persist_dir, "faiss.index")) and
        os.path.exists(os.path.join(persist_dir, "metadata.pkl"))
    )

@st.cache_resource(show_spinner=False)
def load_rag(persist_dir: str, embedding_model: str, llm_model: str, data_dir: str):
    from src.search import RAGSearch
    return RAGSearch(
        persist_dir=persist_dir,
        embedding_model=embedding_model,
        llm_model=llm_model,
        data_dir=data_dir,
    )

from datetime import datetime
def now_time() -> str:
    return datetime.now().strftime("%I:%M %p")

def render_message(role: str, content: str, time: str):
    if role == "user":
        st.markdown(f"""
        <div class="message-row user">
            <div class="message-avatar user">You</div>
            <div class="message-content">
                <div class="message-bubble user">{content}</div>
                <div class="message-time user">{time}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="message-row">
            <div class="message-avatar bot">🤖</div>
            <div class="message-content">
                <div class="message-bubble bot">{content}</div>
                <div class="message-time">{time}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("""
    <div class="sidebar-brand">
        <div class="sidebar-brand-icon">💬</div>
        <div>
            <div class="sidebar-brand-text">RAG Chat</div>
            <div class="sidebar-brand-sub">Enterprise Knowledge Base</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="section-label">⚙️ Configuration</div>', unsafe_allow_html=True)

    persist_dir = st.text_input(
        "Storage Path",
        value="faiss_store",
        placeholder="FAISS store path",
        help="Directory where the vector index is stored"
    )
    
    embedding_model = st.selectbox(
        "Embedding Model",
        ["all-mpnet-base-v2", "all-MiniLM-L6-v2", "paraphrase-MiniLM-L3-v2"],
        help="Select the embedding model for document retrieval"
    )
    
    llm_model = st.selectbox(
        "Language Model",
        ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        help="Select the LLM for generating responses"
    )
    
    top_k = st.slider(
        "Context Chunks",
        min_value=1, max_value=10, value=5,
        help="Number of relevant chunks to retrieve (higher = more context)"
    )

    st.markdown('<div class="section-label">📁 Knowledge Base</div>', unsafe_allow_html=True)

    data_dir = st.text_input(
        "Data Directory",
        value="data",
        placeholder="Path to documents",
        help="Directory containing your documents"
    )

    # Index Status
    if index_exists(persist_dir):
        st.markdown('<div class="status-indicator status-success"><span class="status-dot"></span>Index Ready</div>', unsafe_allow_html=True)
        
        # Show KB stats if available
        stats_path = os.path.join(persist_dir, "kb_stats.json")
        if os.path.exists(stats_path):
            import json
            with open(stats_path) as f:
                stats = json.load(f)
            st.markdown(
                f"<div style='font-size:12px;color:{COLORS['text-secondary']};margin-top:4px'>"
                f"📄 {stats.get('total_files',0)} files · 📊 {stats.get('total_chunks',0)} chunks</div>",
                unsafe_allow_html=True,
            )
    else:
        st.markdown('<div class="status-indicator status-warning"><span class="status-dot"></span>No Index Found</div>', unsafe_allow_html=True)

    # Build Index Button
    if st.button("🔄 Build / Rebuild Index", use_container_width=True):
        with st.spinner("Building index..."):
            try:
                from src.data_loader import load_all_documents
                from src.vectorstore import FaissVectorStore
                docs = load_all_documents(data_dir)
                if not docs:
                    st.error(f"No documents found in '{data_dir}'")
                else:
                    vs = FaissVectorStore(persist_dir, embedding_model)
                    vs.build_or_update(data_dir=data_dir)
                    load_rag.clear()
                    st.success(f"✅ Indexed {len(docs)} documents")
                    st.rerun()
            except Exception as e:
                st.error(f"Build failed: {e}")

    st.markdown('<div class="section-label">🔑 API Status</div>', unsafe_allow_html=True)

    groq_key = os.getenv("GROQ_API_KEY", "")
    if groq_key:
        st.markdown('<div class="status-indicator status-success"><span class="status-dot"></span>GROQ API Ready</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-indicator status-error"><span class="status-dot"></span>GROQ_API_KEY Missing</div>', unsafe_allow_html=True)

    # Session Info
    st.markdown('<div class="section-label">💬 Session</div>', unsafe_allow_html=True)
    
    msg_count = len(st.session_state.get("messages", []))
    st.markdown(
        f"<div style='font-size:13px;color:{COLORS['text-secondary']};margin-bottom:12px'>"
        f"Messages: {msg_count}</div>",
        unsafe_allow_html=True,
    )

# Main Content
st.markdown("""
<div class="main-header">
    <div class="main-title">Knowledge Base Chat</div>
    <div class="main-subtitle">Ask questions about your documents · Powered by RAG</div>
    <hr class="divider">
</div>
""", unsafe_allow_html=True)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Chat Container
st.markdown('<div class="chat-container" id="chat-container">', unsafe_allow_html=True)
st.markdown('<div class="chat-messages">', unsafe_allow_html=True)

if not st.session_state.messages:
    st.markdown("""
    <div class="empty-state">
        <div class="empty-icon">🧠</div>
        <div class="empty-title">How can I help you today?</div>
        <div class="empty-text">Ask me anything about your knowledge base<br>or upload documents to get started</div>
    </div>
    """, unsafe_allow_html=True)
else:
    for msg in st.session_state.messages:
        render_message(msg["role"], msg["content"], msg.get("time", ""))

st.markdown('</div>', unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# Clear Chat Button (only show if there are messages)
if st.session_state.messages:
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("🗑️ Clear Chat", key="clear_chat", help="Clear all messages"):
            st.session_state.messages = []
            st.rerun()

# Chat Input
if prompt := st.chat_input("Type your message here..."):
    if not os.getenv("GROQ_API_KEY"):
        st.error("❌ GROQ_API_KEY is not set in your .env file")
        st.stop()

    if not index_exists(persist_dir):
        st.error("❌ No index found. Please build the index first.")
        st.stop()

    t = now_time()
    st.session_state.messages.append({"role": "user", "content": prompt, "time": t})

    # Show user message immediately
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    render_message("user", prompt, t)

    # Show typing indicator
    st.markdown("""
    <div class="typing-indicator">
        <div class="message-avatar bot">🤖</div>
        <div class="typing-bubble">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    # Get response
    with st.spinner(""):
        try:
            rag = load_rag(persist_dir, embedding_model, llm_model, data_dir)
            history = st.session_state.messages[:-1]
            answer = rag.search_and_summarize(prompt, top_k=top_k, chat_history=history)
        except Exception as e:
            answer = f"❌ Error: {str(e)}"

    t2 = now_time()
    st.session_state.messages.append({"role": "assistant", "content": answer, "time": t2})
    st.rerun()

# Auto-scroll to bottom with JavaScript
st.markdown("""
<script>
function scrollToBottom() {
    const container = document.getElementById('chat-container');
    if (container) {
        container.scrollTop = container.scrollHeight;
    }
}
scrollToBottom();
</script>
""", unsafe_allow_html=True)