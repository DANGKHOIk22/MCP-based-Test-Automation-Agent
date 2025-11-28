
import asyncio
from typing import Annotated, Any, Dict, List, Optional, TypedDict,Literal
from langchain_core.messages import (
    BaseMessage,
    ToolMessage,
)
from langgraph.graph import StateGraph, END
from pydantic import BaseModel, Field
class ToolCall(BaseModel):
   """Represents a single tool call with a tool name and arguments."""
   name: str = Field(..., description="The name of the tool to be called.")
   arguments: Dict[str, Any] = Field(..., description="The arguments for the tool call.")

class SessionState:
    def __init__(self, message_id: str):
        self.message_id: str = message_id
        self.execution_success: List[Dict[str, Any]] = []
        self.num_messages: int = 0
        self.final_code: str = ''
        self.futures_map: Dict[str, asyncio.Future] = {}
        
        # New variables
        self.revision_code_count: int = 0
        self.target_language: str = ""
        self.task_type: str = ""
        self.revision_code: str = ""
        self.transfer_code: str = ""
        self.generated_code: str = ""
        self.user_prompt: str = ""
        self.input_tags: str = ""
        self.click_tags: str = ""
        self.select_tags: str = ""
        self.hover_tags: str = ""
        self.drag_tags: str = ""
        self.drop_tags: str = ""
        self.upload_tags: str = ""
        self.checking: int = 0
        self.user_feedback: List[str] = [""]
        self.reflection: str = ""
        self.instructions: str = ""
        self.awaiting: str = ""

class ToolExecutionDeclinedError(Exception):
   """Custom exception when the user declines to execute a tool."""
   pass
class GraphState(TypedDict):
    """Defines the state structure for the agent graph."""

    # Messaging & tool execution
    messages: Annotated[List["BaseMessage"], "add_messages"]
    last_execution_error: Optional["ToolMessage"]
    latest_tool_output: Optional["ToolMessage"]

    # Feedback & planning
    observer_feedback: Dict
    request: str
    plan: Dict
    critic_feedback_plan: str
    critic_feedback_bug: Dict

    # Execution step state
    current_step: int
    step_result: str
    revision_plan_count: int
    revision_bug_count: int
    error_message: str

    # Tool management
    tools: Dict
    risky_tool_executed: bool
    tool_to_execute: Dict
    target_tool_in_step: str
    planned_tool_calls: List["ToolCall"]

    # Routing & IDs
    message_id: str
    next_node: str

    # Input & task context
    raw_html: str
    raw_text: str
    task_type: Literal["review", "transfer", "generate"]
    input_code: str
    target_language: str

    # Code revisions & generation
    revision_code_count: int
    revision_code: str
    transfer_code: str
    generated_code: str

    # User interaction
    user_prompt: str
    input_tags: str
    click_tags: str
    select_tags: str
    hover_tags: str
    drag_tags: str
    drop_tags: str
    upload_tags: str

    # Evaluation & feedback
    checking: int
    user_feedback: List[str]
    reflection: str
    instructions: str
    output: str
    awaiting: str