from pydantic import BaseModel, Field
from typing import Optional

class Chat(BaseModel):
    id: Optional[str] = Field(alias="_id")
    user_id: str
    title: str
    created_at: Optional[str] = None

class ChatCreate(BaseModel):
    user_id: str
    title: str

class ChatRenameRequest(BaseModel):
    new_title: str
