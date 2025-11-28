from fastapi import APIRouter
from database.schemas.model_schema import ModelRequest

router = APIRouter()
current_model = {"model": "version1"}

AVAILABLE_VERSIONS = ["version1", "version2", "version3"]

@router.get("/get_available_versions")
async def get_available_versions():
    return {"available_versions": AVAILABLE_VERSIONS}

@router.post("/set_selected")
async def set_selected_model(request: ModelRequest):
    global current_model
    current_model["model"] = request.model
    return {"message": "Selected model updated", "current_model": current_model}
