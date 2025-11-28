from fastapi import APIRouter, HTTPException
from database.db_connect import db
from database.schemas.chat_schema import Chat, ChatCreate, ChatRenameRequest
from datetime import datetime, timezone
from bson import ObjectId

router = APIRouter()

@router.post("/create")
def create_chat(chat: ChatCreate):
    new_chat = {
        "user_id": chat.user_id,
        "title": chat.title,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    result = db.chats.insert_one(new_chat)
    return {"message": "Chat created", "chat_id": str(result.inserted_id)}

@router.get("/get_chat_user/{user_id}")
def get_chat_user(user_id: str):
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    chats = list(db.chats.find({"user_id": str(obj_id)}))  # user_id là string trong DB

    if not chats:
        raise HTTPException(status_code=404, detail="No chats found for this user")

    # Chuyển _id từ ObjectId về string để trả JSON hợp lệ
    for chat in chats:
        chat["_id"] = str(chat["_id"])

    return chats

@router.delete("/delete/{chat_id}")
def delete_chat(chat_id: str):
    try:
        obj_id = ObjectId(chat_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid chat_id format")

    result = db.chats.delete_one({"_id": obj_id})
    db.messages.delete_many({"chat_id": chat_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")

    return {"status": "success", "message": "Chat deleted successfully"}

@router.put("/rename/{chat_id}")
def rename_chat(chat_id: str, payload: ChatRenameRequest):
    # Kiểm tra ObjectId hợp lệ
    if not ObjectId.is_valid(chat_id):
        raise HTTPException(status_code=400, detail="Invalid chat ID")

    # Tìm chat cần rename
    chat = db.chats.find_one({"_id": ObjectId(chat_id)})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # Cập nhật title
    result = db.chats.update_one(
        {"_id": ObjectId(chat_id)},
        {"$set": {"title": payload.new_title}}
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=400, detail="Rename failed or title unchanged")

    return {"status": "success", "message": "Chat renamed successfully", "chat_id": chat_id, "new_title": payload.new_title}
