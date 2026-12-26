from typing import Literal, TypedDict, NotRequired
from pydantic import BaseModel, Field, ConfigDict
from .model import MODELS

class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(min_length=1)
    category: str
    summary: str
    key_points: list[str]
    code: str | None = None
    follow_up_questions: list[str]

class Turn(TypedDict):
    provider: NotRequired[str]
    role: Literal["user", "assistant"]
    text: str
    mode: str

class Rename(BaseModel):
    title: str = Field(min_length=1, max_length=100)

class RequestBody(BaseModel):
    session_id: str
    message: str = Field(default="", max_length=12000)
    mode: Literal["Chat","Code","Summary","Interview","JSON"] = "Chat"
    instructions: str = Field(default="", max_length=2000)
    model: str = MODELS[0]
    temperature: float = Field(default=.4, ge=0, le=1)
    max_tokens: int = Field(default=1024, ge=64, le=4096)
    regenerate: bool = False
    stream: bool = True
