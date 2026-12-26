import os
from time import time_ns
from uuid import uuid4
from sqlalchemy import create_engine, JSON, update
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped, Session
from fastapi import HTTPException
from .schemas import Turn

engine = create_engine(os.getenv("CHAT_DB", "sqlite:///./conversa.db"))

class Base(DeclarativeBase):
    pass

class Chat(Base):
    __tablename__ = "chats"
    id: Mapped[str] = mapped_column(primary_key=True, default=lambda: uuid4().hex)
    owner: Mapped[str] = mapped_column(index=True)
    title: Mapped[str] = mapped_column(default="New chat")
    updated: Mapped[int] = mapped_column(default=time_ns)
    messages: Mapped[list[Turn]] = mapped_column(JSON, default=list)

Base.metadata.create_all(engine)

def read(db, owner, key):
    row = db.get(Chat, key)
    if not row or row.owner != owner:
        raise HTTPException(404, "Chat unavailable")
    return row

def save(row, messages, title):
    with Session(engine) as db:
        result = db.execute(update(Chat).where(
            Chat.id == row.id, Chat.owner == row.owner, Chat.updated == row.updated
        ).values(messages=messages, title=title, updated=time_ns()))
        db.commit()
        return result.rowcount == 1
