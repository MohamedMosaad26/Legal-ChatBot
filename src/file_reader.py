import base64
import mimetypes
from pathlib import Path
import pymupdf

from src.llm import generate_answer
from src.retriever import LegalRetriever

LEGAL_REVIEW_PROMPT = (
    "أنت مستشار قانوني مصري. راجع المستند أو الصورة المرفقة (مثل قرار فصل أو عقد عمل أو إنذار) "
    "وقارنها بالمواد القانونية المرفقة من قانون العمل المصري رقم 14 لسنة 2025 أو الدستور المصري. "
    "وضّح بوضوح هل الإجراء سليم قانونًا أم فيه مخالفات، واذكر السبب ورقم المادة التي اعتمدت عليها."
)


def _format_legal_context(retriever, query):
    matches = retriever.search(query)
    return "\n\n".join(
        f"[{item['source']} - المادة {item['article_number']}]\n{item['text']}"
        for item in matches
    )


def read_and_ask(
    file_input,
    retriever=None,
    question="راجع هذا المستند ووضّح هل هو سليم قانونًا أم فيه مخالفات.",
    filename=None,
    history=None,
):
    retriever = retriever or LegalRetriever()

    if isinstance(file_input, (str, Path)):
        path = Path(file_input)
        file_bytes = path.read_bytes()
        name = filename or path.name
    else:
        file_bytes = file_input
        name = filename or "file"

    ext = Path(name).suffix.lower()

    if ext == ".pdf":
        with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
            full_text = "\n".join(page.get_text("text") for page in doc).strip()
        if not full_text:
            return "لم يتم العثور على نص قابل للقراءة داخل ملف الـ PDF."

        legal_context = _format_legal_context(retriever, f"{question} {full_text[:500]}")
        user_content = (
            f"المواد القانونية المرجعية:\n{legal_context}\n\n"
            f"محتوى المستند المرفق (PDF):\n{full_text}\n\n"
            f"طلب المستخدم: {question}"
        )
        return generate_answer(LEGAL_REVIEW_PROMPT, user_content, history=history)

    mime_type = mimetypes.guess_type(name)[0] or "image/png"
    image_b64 = base64.b64encode(file_bytes).decode("utf-8")
    image_part = {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_b64}"}}

    extracted_text = generate_answer(
        "استخرج النص المكتوب في الصورة أو لخّص موضوعها القانوني في سطرين فقط.",
        [{"type": "text", "text": "ما النص أو الموضوع الموجود في هذه الصورة؟"}, image_part],
    )
    legal_context = _format_legal_context(retriever, f"{question} {extracted_text[:500]}")
    user_content = [
        {
            "type": "text",
            "text": (
                f"المواد القانونية المرجعية:\n{legal_context}\n\n"
                f"طلب المستخدم: {question}"
            ),
        },
        image_part,
    ]
    return generate_answer(LEGAL_REVIEW_PROMPT, user_content, history=history)
