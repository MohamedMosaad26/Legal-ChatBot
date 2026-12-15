import uuid

from src import db
from src.file_reader import read_and_ask

WELCOME_MESSAGE = (
    "مرحبًا! اسألني أي سؤال عن قانون العمل المصري الجديد (رقم 14 لسنة 2025) أو الدستور المصري."
)
DEFAULT_FILE_QUESTION = "راجع هذا المستند ووضّح هل هو سليم قانونًا أم فيه مخالفات."


class ChatManager:
    def __init__(self, chatbot):
        self.chatbot = chatbot
        chats = db.list_chats()
        self.current_chat_id = chats[0]["id"] if chats else uuid.uuid4().hex

    def new_chat(self):
        self.current_chat_id = uuid.uuid4().hex
        return self.current_chat_id

    def select_chat(self, chat_id):
        self.current_chat_id = chat_id

    def delete_chat(self, chat_id):
        db.delete_chat(chat_id)
        if chat_id == self.current_chat_id:
            chats = db.list_chats()
            self.current_chat_id = chats[0]["id"] if chats else uuid.uuid4().hex

    def list_chats(self):
        return [
            {
                "id": chat["id"],
                "title": chat["title"],
                "is_active": chat["id"] == self.current_chat_id,
            }
            for chat in db.list_chats()
        ]

    def get_messages(self):
        return [{"role": "assistant", "content": WELCOME_MESSAGE}] + db.get_messages(
            self.current_chat_id
        )

    def add_user_message(self, question="", filename=None):
        raw_question = (question or "").strip()
        effective = raw_question or (DEFAULT_FILE_QUESTION if filename else "")
        display_text = f"📎 {filename}\n\n{effective}" if filename else effective
        db.save_message(self.current_chat_id, "user", display_text)
        return display_text

    def reply(self, question="", file_bytes=None, filename=None):
        history = db.get_messages(self.current_chat_id)[:-1]
        raw_question = (question or "").strip()

        if file_bytes is not None:
            effective = raw_question or DEFAULT_FILE_QUESTION
            answer = read_and_ask(
                file_bytes,
                retriever=self.chatbot.retriever,
                question=effective,
                filename=filename,
                history=history,
            )
        else:
            answer = self.chatbot.ask(raw_question, history=history)

        db.save_message(self.current_chat_id, "assistant", answer)
        return answer
