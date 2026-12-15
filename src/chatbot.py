from src.llm import generate_answer
from src.retriever import LegalRetriever

SYSTEM_PROMPT = (
    "أنت مساعد قانوني مصري. أجب عن سؤال المستخدم بوضوح وباختصار بالاعتماد فقط على "
    "المواد القانونية المرفقة، واذكر اسم القانون ورقم المادة التي اعتمدت عليها. "
    "إذا لم تكن الإجابة موجودة في المواد المرفقة، اعتذر وقل إن المواد المتاحة لا تغطي السؤال."
)


class LegalChatbot:
    def __init__(self):
        self.retriever = LegalRetriever()

    def ask(self, question, history=None):
        matches = self.retriever.search(question)
        context = "\n\n".join(
            f"[{item['source']} - المادة {item['article_number']}]\n{item['text']}"
            for item in matches
        )
        user_prompt = f"المواد القانونية المرجعية:\n{context}\n\nسؤال المستخدم: {question}"
        return generate_answer(SYSTEM_PROMPT, user_prompt, history=history)
