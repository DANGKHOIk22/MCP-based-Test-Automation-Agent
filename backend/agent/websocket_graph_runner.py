from fastapi import WebSocket, WebSocketDisconnect
import uuid
import json
import asyncio
import re
from typing import Dict, List, Optional, Any

from langgraph.graph import StateGraph, END
import functools
from utils.agent_utils import (
    create_response,
)
from graph_nodes_tool import (
    supervisor_node,
    off_topic_node,
    planner_node,
    tool_planner_node,
    executor_node,
    critic_tool_node,
    critic_param_node,
    observer_node,
    critic_plan_node,
    route_after_supervisor,
    route_after_execution,
    route_after_observer,
    TOOL_DESCR,
)

from graph_nodes_code import (
    review_node,
    transfer_node,
    generate_node,
    feedback_interpreter_node,
    route_after_check_node,
    code_analysis,
    reflection_node,
    route_task_type_node,
    wait_for_user_input
)

from graph_state import SessionState, GraphState
from langgraph.checkpoint.memory import MemorySaver

TOOL_MAP_STORE: Dict[str, Any] = {}


async def _handle_code_generation_session(
    ws: WebSocket,
    message_id: str,
    futures_map: Dict[str, asyncio.Future],
    execution_success: List,  # Use 'List' from typing for clarity
) -> Optional[str]:  # Return type can be None
    """
    Handles the interactive code generation session, including replaying past tools.
    """
    loop = asyncio.get_running_loop()

    # --- Step 1 & 2: Start the session and get the sessionId ---
    start_tool_call_id = str(uuid.uuid4())
    start_future = loop.create_future()
    futures_map[start_tool_call_id] = start_future

    await ws.send_json(
        create_response(
            message_id=message_id,
            tool="start_codegen_session",
            args={},
            tool_call_id=start_tool_call_id,
            headless=True,
        )
    )

    # Wait for the client to acknowledge the start and provide a session ID
    start_result_payload = await start_future
    futures_map.pop(start_tool_call_id, None)

    # Note: Assumes the client sends back a payload with 'sessionId'
    # This data access might need adjustment based on your client's actual response.
    response_data = json.loads(
        start_result_payload.get("result", {}).get("result", {})["content"][0]["text"]
    )
    print("----response_data", response_data)
    session_id = response_data.get("sessionId")
    if not session_id:
        print("[CodeGen] WARN: Did not receive a session ID from the client.")

    # --- Step 3: Replay all previously successful tool calls ---
    print(
        f"[CodeGen] Replaying {len(execution_success)} successful tool(s) for session {session_id}."
    )

    for tool in execution_success:
        tool_call_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        futures_map[tool_call_id] = future  # Tạm thời thêm vào để tránh warning

        await ws.send_json(
            create_response(
                message_id=message_id,
                tool=tool["name"],
                args=tool["arguments"],
                tool_call_id=tool_call_id,
                headless=True,
            )
        )
        result = await future

    # --- Step 4 & 5: End the session and get the final code ---
    end_tool_call_id = str(uuid.uuid4())
    end_future = loop.create_future()  # <-- Create a NEW future
    futures_map[end_tool_call_id] = end_future

    await ws.send_json(
        create_response(
            message_id=message_id,
            tool="end_codegen_session",
            args={"sessionId": session_id},
            tool_call_id=end_tool_call_id,
            headless=True,
        )
    )

    print("------------execution_success-----------", execution_success)
    # Wait for the client to send the final code
    end_result_payload = await end_future
    futures_map.pop(end_tool_call_id, None)

    # This access is simplified; adjust if your structure is more nested.

    response_data = json.loads(
        end_result_payload.get("result", {}).get("result", {})["content"][0]["text"]
    )
    print("----response_data", response_data)
    code = response_data.get("testCode")
    futures_map.clear()
    return str(code)


async def handle_websocket_session(ws: WebSocket, TOOL_MAP_STORE):
    """
    Manages the entire lifecycle of a WebSocket session, including graph
    compilation, execution, and message dispatching.
    """
    thread_id = str(uuid.uuid4())
    print(f"[WebSocket] New session started with Thread ID: {thread_id}")
    config = {"configurable": {"thread_id": thread_id}}

    session_state = SessionState(message_id="")
    # Build and compile the graph once per connection
    workflow = StateGraph(GraphState)
    bound_supervisor = functools.partial(supervisor_node, ws=ws, session_state=session_state)
    bound_off_topic = functools.partial(off_topic_node, ws=ws)
    bound_planner = functools.partial(planner_node, ws=ws)
    bound_tool_planner = functools.partial(tool_planner_node, ws=ws)
    bound_executor = functools.partial(
        executor_node, ws=ws, session_state=session_state
    )
    bound_observer = functools.partial(observer_node, ws=ws)
    bound_critic_tool = functools.partial(critic_tool_node, ws=ws)
    bound_critic_param = functools.partial(critic_param_node, ws=ws)
    bound_critic_plan = functools.partial(critic_plan_node, ws=ws)
    bound_code_analysis = functools.partial(route_task_type_node, ws=ws, session_state=session_state)
    bound_review_code = functools.partial(review_node, ws=ws, session_state=session_state)
    bound_transfer_code = functools.partial(transfer_node, ws=ws, session_state=session_state)
    bound_generate_code = functools.partial(generate_node, ws=ws, session_state=session_state)
    bound_feedback_interpreter = functools.partial(feedback_interpreter_node, ws=ws, session_state=session_state)
    bound_reflection_node = functools.partial(reflection_node, ws=ws, session_state=session_state)
    bound_route_after_check = functools.partial(route_after_check_node, ws=ws, session_state=session_state)
    bound_wait_for_user_input = functools.partial(wait_for_user_input, ws=ws, session_state=session_state)

    workflow.add_node("supervisor", bound_supervisor)

    workflow.add_node("off_topic", bound_off_topic)
    workflow.add_node("planner", bound_planner)
    workflow.add_node("tool_planner", bound_tool_planner)
    workflow.add_node("executor", bound_executor)
    workflow.add_node("critic_tool", bound_critic_tool)
    workflow.add_node("critic_param", bound_critic_param)
    workflow.add_node("critic_plan", bound_critic_plan)
    workflow.add_node("observer", bound_observer)
    workflow.add_node("router", bound_code_analysis)
    workflow.add_node("review", bound_review_code)
    workflow.add_node("transfer", bound_transfer_code)
    workflow.add_node("generate", bound_generate_code)
    workflow.add_node("feedback_interpreter", bound_feedback_interpreter)
    workflow.add_node("reflection", bound_reflection_node)
    workflow.add_node("route_after_check", bound_route_after_check)
    workflow.add_node("wait_for_user_input", bound_wait_for_user_input)

    workflow.set_entry_point("supervisor")
    workflow.add_edge("off_topic", END)
    workflow.add_edge("planner", "tool_planner")
    workflow.add_edge("tool_planner", "executor")
    workflow.add_edge("observer", "tool_planner")
    workflow.add_edge("critic_tool", "tool_planner")
    workflow.add_edge("critic_param", "tool_planner")
    workflow.add_edge("critic_plan", "tool_planner")

    workflow.add_conditional_edges(
        "supervisor",
        route_after_supervisor,
        {
            "planner": "planner", 
            "off_topic": "off_topic", 
            "router": "router",
            "wait_for_user_input": "wait_for_user_input"
        },
    )
    workflow.add_conditional_edges(
        "executor",
        route_after_execution,
        {
            "critic_tool": "critic_tool",
            "critic_param": "critic_param",
            "critic_plan" : "critic_plan",
            "observer": "observer",
            "tool_planner": "tool_planner",
            END: END,
        },
    )
    workflow.add_conditional_edges(
        "observer",
        route_after_observer,
        {
            "tool_planner": "tool_planner",
            "critic_param": "critic_param",
            "critic_tool": "critic_tool",
        },
    )
    
    workflow.add_conditional_edges(
        "router",
        code_analysis,
        {
            "review_code": "review",
            "transfer_code": "transfer",
            "generate_code": "generate",
        },
    )

    workflow.add_edge("review", "reflection")
    workflow.add_edge("transfer", "reflection")
    workflow.add_edge("generate", "reflection")
    workflow.add_edge("reflection", "route_after_check")

    workflow.add_conditional_edges(
        "wait_for_user_input",
        lambda x: x["next"], {
            "feedback_interpreter": "feedback_interpreter",
            "end": END
        }
    )

    workflow.add_edge("feedback_interpreter", "review")

    memory = MemorySaver()
    graph = workflow.compile(checkpointer=memory)

    # These state variables are managed by the websocket connection itself
    num_messages = 0
    final_code: str = ""
    last_node = ""
    # last_node_event = asyncio.Event()

    async def run_graph_for_prompt(input_data: dict, message_id: str):
        nonlocal num_messages, final_code, last_node
        session_state.message_id = message_id

        try:
            async for event in graph.astream(
                input_data, config={**config, "recursion_limit": 100}
            ):
                for key, value in event.items():
                    print(
                        f"--- Event (Thread '{thread_id}'): Node '{key}' finished ---"
                    )
                    last_node = key
                    # last_node_event.set()
                    # print(last_node)

            if (
                last_node
                and last_node != "off_topic"
                and last_node != "route_after_check"
                and last_node != "wait_for_user_input"
            ):
                # Generate code based on the successful tool calls during the graph run
                code = await _handle_code_generation_session(
                    ws,
                    message_id,
                    session_state.futures_map,
                    session_state.execution_success,
                )

                if session_state.num_messages == 0:
                    session_state.final_code = code
                else:
                    # Your code merging logic
                    match = re.search(r"=> \{\s*(.*?)\s*\}\);", code, re.DOTALL)
                    if match:
                        code_to_inject = match.group(1).strip()
                        insertion_point = final_code.rfind("});")
                        if insertion_point != -1:
                            indentation = "    "
                            replacement_block = f"\n{indentation}{code_to_inject}\n"
                            final_code = (
                                final_code[:insertion_point]
                                + replacement_block
                                + final_code[insertion_point:]
                            )

                await ws.send_json(
                    create_response(
                        message_id=message_id, code=session_state.final_code
                    )
                )
                await ws.send_json(
                    create_response(
                        message_id=message_id,
                        text="--- \n ✅ Ready to generate the MCP code. Do you want to review it first or just transfer?",
                        is_final=True,
                    )
                )
            # Signal the overall task is done
            session_state.num_messages += 1

            # Clear the list of successful tools for the next prompt
            session_state.execution_success.clear()

        except Exception as e:
            print(
                f"[GraphRunner] Error during graph execution for thread '{thread_id}': {e}"
            )
            await ws.send_json(
                {"status": "error", "message": str(e), "message_id": message_id}
            )

    # Main message dispatch loop
    try:
        while True:
            message = await ws.receive_json()
            message_type = message.get("type")

            if message_type == "tool_result":
                payload = message.get("payload", {})
                tool_call_id = message.get("tool_call_id")
                if tool_call_id in session_state.futures_map:
                    print(
                        f"[Dispatcher] Resolving future for tool call ID {tool_call_id}"
                    )
                    session_state.futures_map.pop(tool_call_id).set_result(payload)
                else:
                    print(
                        f"[WARN] Received result for unknown tool call ID: {tool_call_id}"
                    )

            elif message_type == "prompt":
                if session_state.revision_code_count == 4 or session_state.awaiting == "end":
                    session_state.revision_code_count = 0
                    session_state.target_language = ""
                    session_state.task_type = ""
                    session_state.revision_code = ""
                    session_state.transfer_code = ""
                    session_state.generated_code = ""
                    session_state.user_prompt = ""
                    session_state.input_tags = ""
                    session_state.click_tags = ""
                    session_state.select_tags = ""
                    session_state.hover_tags = ""
                    session_state.drag_tags = ""
                    session_state.drop_tags = ""
                    session_state.upload_tags = ""
                    session_state.checking = 0
                    session_state.user_feedback = [""]
                    session_state.reflection = ""
                    session_state.instructions = ""
                    session_state.awaiting = ""
            
                if session_state.num_messages == 0:
                    tool_response = TOOL_MAP_STORE.get("playwright", {}).get("tools", [])
                    for tool in tool_response:
                        TOOL_DESCR[tool['name']] = tool['description']
                    input_data = {
                        "request": message['text'], 
                        "message_id": message['message_id'], 
                        "tools": tool_response, 
                        "risky_tool_executed": False,
                        "target_tool_in_step": '',
                        "raw_html": '',
                        "raw_text": '',
                        "task_type": "",
                        "input_code": session_state.final_code,
                        "target_language": "",
                        "revision_code_count": 0,
                        "revision_code": "",
                        "transfer_code": "",
                        "generated_code": "",
                        "user_prompt": "",
                        "input_tags": "",
                        "click_tags": "",
                        "select_tags": "",
                        "hover_tags": "",
                        "drag_tags": "",
                        "drop_tags": "",
                        "upload_tags": "",
                        "checking": 0,
                        "user_feedback": [""],
                        "reflection": "",
                        "instructions": "",
                        "awaiting": session_state.awaiting,
                        }
                else:
                    input_data = {
                        "request": message['text'], 
                        "message_id": message['message_id'],
                        "input_code": session_state.final_code,
                        "task_type": session_state.task_type,
                        "target_language": session_state.target_language,
                        "revision_code_count": session_state.revision_code_count,
                        "revision_code": session_state.revision_code,
                        "transfer_code": session_state.transfer_code,
                        "generated_code": session_state.generated_code,
                        "user_prompt": session_state.user_prompt,
                        "input_tags": session_state.input_tags,
                        "click_tags": session_state.click_tags,
                        "select_tags": session_state.select_tags,
                        "hover_tags": session_state.hover_tags,
                        "drag_tags": session_state.drag_tags,
                        "drop_tags": session_state.drop_tags,
                        "upload_tags": session_state.upload_tags,
                        "checking": session_state.checking,
                        "user_feedback": session_state.user_feedback,
                        "reflection": session_state.reflection,
                        "instructions": session_state.instructions,
                        "awaiting": session_state.awaiting,
                    }

                # Launch the self-contained graph task and immediately go back to listening
                asyncio.create_task(run_graph_for_prompt(input_data, message['message_id']))

    except WebSocketDisconnect:
        print(f"[Agent] Client disconnected. Session '{thread_id}' closing.")
    except Exception as e:
        print(f"[Agent] Error in main loop for thread '{thread_id}': {e}")
    finally:
        print(f"[WebSocket] Session '{thread_id}' finished.") 