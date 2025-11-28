from pydantic import BaseModel, Field
from typing import Optional, Literal

class Message(BaseModel):
    id: Optional[str] = Field(alias="_id")
    chat_id: str
    sender: Literal["user", "bot"]
    text: str
    model: Optional[str] = None
    codegen: Optional[list[dict]] = None
    created_at: Optional[str] = None
    is_final: Optional[bool] = True
    code: Optional[dict] = None


class MessageCreate(BaseModel):
    chat_id: str
    sender: Literal["user", "bot"]
    text: str
    model: Optional[str] = None
    codegen: Optional[list[dict]] = None
    code: Optional[dict] = None
