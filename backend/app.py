import uvicorn

from typing import Any, Dict

from fastapi import FastAPI, WebSocket ,Body
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv


# Import all agent logic from the agents.py file
from agent.websocket_graph_runner import (
    handle_websocket_session,
    TOOL_MAP_STORE
)


# -----------------------------
# FastAPI App & Global Store
# -----------------------------

load_dotenv()


app = FastAPI(
    title="Multi-Agent Web Automation API",
    description="An API using a team of AI agents for web automation.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# API Endpoints
# -----------------------------

@app.get("/", summary="Check API status", tags=["Status"])
async def root():
    return {"status": "ok", "message": "API is running."}

@app.post("/toolmap/upload", summary="Receive toolsMap from client", tags=["Tools"])
async def upload_tool_map(payload: Dict[str, Any] = Body(...)):
    TOOL_MAP_STORE.update(payload)
    excluded_tools = {
    "start_codegen_session",
    "end_codegen_session",
    "get_codegen_session",
    "clear_codegen_session",
}

# Clean up tools inside TOOL_MAP_STORE itself
    tools = TOOL_MAP_STORE.get("playwright", {}).get("tools", [])
    TOOL_MAP_STORE["playwright"]["tools"] = [
        tool for tool in tools if tool["name"] not in excluded_tools
    ]
    #print(payload)
    print(f"[API] Tool map received with {len(payload.get('playwright', {}).get('tools', []))} tools.")
    return {"status": "saved"}

# -----------------------------
# WebSocket Endpoint
# -----------------------------


@app.websocket("/ws/invoke")
async def websocket_invoke(ws: WebSocket):
    await ws.accept()
    await handle_websocket_session(ws,TOOL_MAP_STORE)
    #await handle_code_websocket_session(ws)
    


################################### DATABASE ######################################
from database.db_connect import client
from routers import user_routes, chat_routes, message_routes, model_routes

# Đăng ký router
app.include_router(user_routes.router, prefix="/user", tags=["User"])
app.include_router(chat_routes.router, prefix="/chat", tags=["Chat"])
app.include_router(message_routes.router, prefix="/message", tags=["Message"])
app.include_router(model_routes.router, prefix="/model", tags=["Model"])

@app.get("/ping-mongo")
def ping_mongo():
    try:
        result = client.admin.command('ping')
        return {"status": "success", "result": result}
    except Exception as e:
        return {"status": "error", "detail": str(e)}

if __name__ == "__main__":
    uvicorn.run("app:app", host="localhost", port=8000, reload=True)
