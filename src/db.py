from sqlmodel import Field, Session, SQLModel, create_engine, select

from src import config


class Message(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    chat_id: str = Field(index=True)
    role: str
    content: str


config.CHAT_DB.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{config.CHAT_DB.as_posix()}")
SQLModel.metadata.create_all(engine)


def save_message(chat_id: str, role: str, content: str):
    with Session(engine) as session:
        session.add(Message(chat_id=chat_id, role=role, content=content))
        session.commit()


def get_messages(chat_id: str):
    with Session(engine) as session:
        stmt = select(Message).where(Message.chat_id == chat_id).order_by(Message.id)
        rows = session.exec(stmt).all()
        return [{"role": row.role, "content": row.content} for row in rows]


def list_chats():
    with Session(engine) as session:
        rows = session.exec(select(Message).order_by(Message.id)).all()

    chats = {}
    for row in rows:
        if row.chat_id not in chats:
            chats[row.chat_id] = {"id": row.chat_id, "title": None, "last_id": row.id}
        chats[row.chat_id]["last_id"] = row.id
        if row.role == "user" and chats[row.chat_id]["title"] is None:
            text = row.content.strip()
            chats[row.chat_id]["title"] = text[:30] + ("..." if len(text) > 30 else "")

    ordered = sorted(chats.values(), key=lambda c: c["last_id"], reverse=True)
    return [{"id": c["id"], "title": c["title"] or "محادثة جديدة"} for c in ordered]


def delete_chat(chat_id: str):
    with Session(engine) as session:
        rows = session.exec(select(Message).where(Message.chat_id == chat_id)).all()
        for row in rows:
            session.delete(row)
        session.commit()
