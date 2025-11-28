from fastapi import APIRouter, HTTPException
from database.db_connect import db, users_collection, chats_collection, messages_collection
from database.schemas.message_schema import Message, MessageCreate
from datetime import datetime, timezone
from bson import ObjectId
from typing import List

router = APIRouter()

@router.post("/send")
def send_message(msg: MessageCreate):
    # Convert to dict
    msg_dict = msg.dict()

    # Add system-generated fields
    msg_dict["_id"] = ObjectId()
    msg_dict["created_at"] = datetime.now(timezone.utc).isoformat()

    db.messages.insert_one(msg_dict)

    return {"status": "success", "message_id": str(msg_dict["_id"])}

@router.get("/by_user/{user_id}", response_model=List[Message])
def get_messages_by_user(user_id: str):
    # 1. Validate ObjectId
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user_id")

    # 2. Kiểm tra user tồn tại
    user_exists = users_collection.find_one({"_id": ObjectId(user_id)})
    if not user_exists:
        raise HTTPException(status_code=404, detail="User not found")

    # 3. Lấy tất cả chat_id (dạng string) thuộc user_id
    chat_cursor = chats_collection.find({"user_id": user_id}, {"_id": 1})
    chat_ids = [str(chat["_id"]) for chat in chat_cursor]

    if not chat_ids:
        return []
    # 4. Truy vấn tất cả messages có chat_id ∈ chat_ids
    message_cursor = messages_collection.find({"chat_id": {"$in": chat_ids}})
    messages = []

    for doc in message_cursor:
        doc["_id"] = str(doc.get("_id", ""))
        doc["chat_id"] = str(doc.get("chat_id", ""))
        messages.append(Message(**doc))

    return messages

@router.get("/by_chat/{chat_id}", response_model=List[Message])
def get_message_by_chat(chat_id: str):
    # 1. Validate ObjectId
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(status_code=400, detail="Invalid chat_id")

    # 2. Kiểm tra user tồn tại
    chat_exists = chats_collection.find_one({"_id": ObjectId(chat_id)})
    if not chat_exists:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # 3. Truy vấn các messages thuộc chat_id này
    message_cursor = messages_collection.find({"chat_id": chat_id})
    messages = []

    for doc in message_cursor:
        doc["_id"] = str(doc.get("_id", ""))
        doc["chat_id"] = str(doc.get("chat_id", ""))
        messages.append(Message(**doc))

    return messages


