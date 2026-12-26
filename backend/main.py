import json
from pathlib import Path
from uuid import UUID
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import Chat, read, save, engine
from .model import MODELS, SetupError
from .schemas import Rename, RequestBody
from .service import generate
import os
import secrets
from fastapi.security import HTTPBasic
from fastapi.responses import Response

app = FastAPI(title="ConversaAI")
password = os.getenv("APP_PASSWORD")
if os.getenv("REQUIRE_LOGIN") == "1" and not (password and len(password) >= 16):
    raise RuntimeError("Set APP_PASSWORD with at least 16 characters.")

if password:
    basic = HTTPBasic(auto_error=False)

    @app.middleware("http")
    async def private_access(request: Request, call_next):
        if request.url.path != "/api/health":
            try:
                credentials = await basic(request)
            except HTTPException:
                credentials = None
            if not credentials or credentials.username != "admin" or not secrets.compare_digest(
                credentials.password.encode(), password.encode()
            ):
                return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="ConversaAI"'})
        return await call_next(request)

@app.get("/api/health")
def health():
    return {"status":"ok"}

@app.get("/api/models")
def models():
    return MODELS

@app.get("/api/chats")
def chats(x_workspace: UUID = Header()):
    with Session(engine) as db:
        rows = db.execute(select(Chat.id, Chat.title).where(
            Chat.owner == str(x_workspace)).order_by(Chat.updated.desc()))
        return [dict(r._mapping) for r in rows]

@app.post("/api/chats")
def create(x_workspace: UUID = Header()):
    with Session(engine) as db:
        row = Chat(owner=str(x_workspace))
        db.add(row)
        db.commit()
        return {"id":row.id, "title":row.title, "messages":[]}

@app.get("/api/chats/{key}")
def get(key: str, x_workspace: UUID = Header()):
    with Session(engine) as db:
        row = read(db, str(x_workspace), key)
        return {"id":key,"title":row.title,"messages":row.messages}

@app.patch("/api/chats/{key}")
def rename(key: str, body: Rename, x_workspace: UUID = Header()):
    with Session(engine) as db:
        row = read(db, str(x_workspace), key)
        if not body.title.strip():
            raise HTTPException(422, "Empty title")
        if not save(row, row.messages, body.title.strip()):
            raise HTTPException(409)
    return {"ok":True}

@app.delete("/api/chats/{key}/messages")
def clear(key: str, x_workspace: UUID = Header()):
    with Session(engine) as db:
        row = read(db, str(x_workspace), key)
        if not save(row, [], row.title):
            raise HTTPException(409)
    return {"ok":True}

@app.delete("/api/chats/{key}")
def delete(key: str, x_workspace: UUID = Header()):
    with Session(engine) as db:
        db.delete(read(db, str(x_workspace), key))
        db.commit()
    return {"ok":True}

def event(**fields):
    return json.dumps(fields) + "\n"

@app.post("/api")
@app.post("/api/chat")
async def answer(body: RequestBody, request: Request, x_workspace: UUID = Header()):
    if body.model not in MODELS:
        raise HTTPException(422, "Unknown model")
    with Session(engine) as db:
        row = read(db, str(x_workspace), body.session_id)
        db.expunge(row)
    turns, message = row.messages, body.message.strip()
    if body.regenerate and turns:
        message = turns[-2]["text"]
        body.mode = turns[-1]["mode"]
        turns = turns[:-2]
    elif body.regenerate or not message:
        raise HTTPException(422, "Missing question")

    async def events():
        result = ""
        try:
            async for provider, part in generate(body, turns, message):
                if await request.is_disconnected():
                    return
                result += part
                yield event(delta=part, provider=provider)
            if not result.strip():
                raise SetupError("Empty response. Increase the token limit or switch models.")
            messages = turns + [dict(role="user", text=message, mode=body.mode),
                                dict(role="assistant", text=result, mode=body.mode, provider=provider)]
            title = message[:48] if row.title == "New chat" else row.title
            if not save(row, messages, title):
                raise SetupError("Chat changed in another tab. Reload it before retrying.")
            yield event(done=True, title=title)
        except SetupError as exc:
            yield event(error=str(exc))
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            detail = {401:"Check HF_TOKEN.",403:"Check inference permissions.",402:"Check inference credits.",
                      429:"Rate limit reached. Try again shortly."}.get(status)
            yield event(error=detail or ("Could not validate JSON. Increase the token limit or change models."
                        if body.mode=="JSON" else "Generation failed. Check connectivity or change models."))
    return StreamingResponse(events(), media_type="application/x-ndjson")

if Path("dist").is_dir():
    app.mount("/", StaticFiles(directory="dist", html=True))
