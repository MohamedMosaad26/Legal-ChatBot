import streamlit as st

from src.chat_manager import ChatManager
from src.chatbot import LegalChatbot

st.set_page_config(
    page_title="الشات بوت القانوني المصري",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    [data-testid="stMainBlockContainer"],
    [data-testid="stBottomBlockContainer"],
    [data-testid="stSidebarContent"] {
        direction: rtl;
        text-align: right;
    }
    .stChatMessage p, .stChatMessage li {
        direction: rtl;
        text-align: right;
        line-height: 1.8;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_chatbot():
    return LegalChatbot()


if "chat_manager" not in st.session_state:
    st.session_state.chat_manager = ChatManager(load_chatbot())

manager = st.session_state.chat_manager

with st.sidebar:
    st.header("المحادثات")
    if st.button("➕ محادثة جديدة", use_container_width=True):
        manager.new_chat()
        st.rerun()

    st.divider()
    for chat in manager.list_chats():
        col1, col2 = st.columns([3, 1], gap="small")
        if col1.button(
            f"💬 {chat['title']}",
            key=f"chat_{chat['id']}",
            type="primary" if chat["is_active"] else "secondary",
            use_container_width=True,
        ):
            manager.select_chat(chat["id"])
            st.rerun()
        if col2.button(
            "🗑️",
            key=f"del_{chat['id']}",
            type="tertiary",
            use_container_width=True,
        ):
            manager.delete_chat(chat["id"])
            st.rerun()

st.title("⚖️ الشات بوت القانوني المصري")
st.caption("اسأل في قانون العمل المصري رقم 14 لسنة 2025 والدستور المصري")

for message in manager.get_messages():
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input(
    "اكتب سؤالك هنا أو أرفق ملف PDF أو صورة...",
    accept_file=True,
    file_type=["pdf", "jpg", "webp"],
)

if prompt:
    question_text = prompt.text.strip()
    uploaded_file = prompt.files[0] if prompt.files else None

    if question_text or uploaded_file:
        filename = uploaded_file.name if uploaded_file else None
        file_bytes = uploaded_file.getvalue() if uploaded_file else None

        display_text = manager.add_user_message(question_text, filename=filename)
        with st.chat_message("user"):
            st.markdown(display_text)

        with st.chat_message("assistant"):
            with st.spinner("جاري تجهيز الإجابة..."):
                answer = manager.reply(
                    question_text,
                    file_bytes=file_bytes,
                    filename=filename,
                )
            st.markdown(answer)

        st.rerun()