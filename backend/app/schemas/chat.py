from pydantic import BaseModel


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: str


class ChatSummary(BaseModel):
    id: int
    title: str
    model: str
    created_at: str
    updated_at: str


class ChatDetail(ChatSummary):
    messages: list[MessageResponse]


class ChatRequest(BaseModel):
    message: str
    chat_id: int | None = None


class ChatResponse(BaseModel):
    response: str
    chat_id: int | None = None
