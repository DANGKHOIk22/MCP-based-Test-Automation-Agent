from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from database.db_connect import client, users_collection
from database.schemas.user_schema import User, LoginRequest, UserCreate
from datetime import datetime
from bson import ObjectId
from utils.auth_utils import verify_password
from utils.jwt_utils import create_access_token
from passlib.context import CryptContext
from datetime import datetime, timezone


router = APIRouter()
db = client["chatbot"]
users_collection = db["users"]
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@router.post("/login")
def login_user(login_data: LoginRequest):
    user = users_collection.find_one({"email": login_data.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not verify_password(login_data.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token(data={"email": user["email"]})

    return {
        "id": str(user["_id"]),
        "status": "success",
        "message": f"Welcome {user['email']}",
        "token": token,
        "email": user["email"],
        "avatar": user["avatar"]
    }

@router.post("/register")
def register_user(user: UserCreate):
    existing_user = users_collection.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed_pw = pwd_context.hash(user.password)
    new_user = {
        "email": user.email,
        "hashed_password": hashed_pw,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "avatar": "https://res.cloudinary.com/dguvtcgzy/image/upload/v1753688335/xou6bkkh1h45miih4mnt.jpg"  # avatar mặc định
    }

    result = users_collection.insert_one(new_user)
    return {"status": "success", "user_id": str(result.inserted_id)}

@router.get("/{user_id}")
def get_user(user_id: str):
    try:
        obj_id = ObjectId(user_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid user ID format")
    
    user = db.users.find_one({"_id": obj_id}, {"hashed_password": 0})  # Không trả mật khẩu
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user["_id"] = str(user["_id"])  # convert ObjectId -> str để trả JSON hợp lệ
    return user
