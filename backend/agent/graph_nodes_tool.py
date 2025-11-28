import re
import asyncio
import uuid
from fastapi import WebSocket
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from typing import Any, Dict
from langchain_core.messages import (
    ToolMessage,
)
from langgraph.graph import END
from prompt.prompt_tool import (
    critic_plan_prompt,
    critic_param_prompt,
    critic_tool_prompt,
    selector_html_prompt,
    selector_text_prompt,
    off_topic_prompt,
    planner_prompt,
    supervisor_prompt,
    tool_planner_prompt,
)

from graph_state import ToolCall, SessionState, ToolExecutionDeclinedError, GraphState

from utils.agent_utils import (
    extract_thought,
    extract_action,
    extract_json_block,
    extract_meaningful_html,
    extract_meaningful_text,
    extract_steps_from_plan,
    create_response,
    get_llm,
)

TOOL_DESCR: Dict[str, str] = {}
PARAM_CRITIC_TOOLS = {
    "playwright_navigate",
    "playwright_screenshot",
    "playwright_evaluate",
    "playwright_get_visible_html",
}
RISKY_TOOLS = {"playwright_get_visible_html", "playwright_get_visible_text"}
LACK_OF_CONTENT = "lack of html content"
INEFFICIENT_GET = "get visible is not efficient"


# Tool description
custom_tool_definitions = {
    "playwright_console_logs": "Check browser console for JavaScript errors, network failures, or other runtime issues",
    "playwright_get_visible_text": "Verify if the page loaded correctly and content is accessible",
    "playwright_get_visible_html": "Examine the actual HTML structure to see if elements exist with expected selectors",
    "playwright_navigate": "Re-navigate to the URL if there was a navigation failure",
    "playwright_go_back": "Navigate browser history if needed",
    "playwright_go_forward": "Navigate browser history if needed",
    "playwright_evaluate": "Execute JavaScript to check page state, element existence, or manually trigger actions",
    "playwright_close": "Close and restart the browser session if there's a persistent issue",
    # "playwright_press_key": "Try keyboard interactions if clicking fails",
    "playwright_hover": "Use hover before clicking if elements need to be revealed",
    "playwright_drag": "For drag-and-drop operations if standard clicks don't work",
    # "playwright_iframe_click": "Use if the target element for a click is inside a nested frame or iframe",
    # "playwright_iframe_fill": "Use to fill an input field that is inside a nested frame or iframe"
}

MAX_REVISIONS = 4


async def supervisor_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    """
    This node uses the LLM chain to decide which agent should handle the request next.
    """
    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text="",
            )
        )
    llm = get_llm("supervisor")

    supervisor_prompt_template = ChatPromptTemplate.from_messages([supervisor_prompt])
    supervisor_chain = supervisor_prompt_template | llm | StrOutputParser()
    response = await supervisor_chain.ainvoke({"request": state["request"], "awaiting": session_state.awaiting})
    response_action = extract_action(response)
   
    print(f"--- SUPERVISOR: Routing to '{response_action}'---")

    return {"next_node": response_action.strip()}


async def off_topic_node(state: GraphState, ws: WebSocket = None) -> dict:
    """
    Handles off-topic user requests by providing a general response.
    """
    print("--- OFF TOPIC: Handling non-automation question ---")


    llm = get_llm("off_topic")

    prompt = ChatPromptTemplate.from_messages(
        [("system", off_topic_prompt), ("human", "{input}")]
    )

    off_topic_chain = prompt | llm | StrOutputParser()
    response = await off_topic_chain.ainvoke({"input": state["request"]})

    if ws:
        await ws.send_json(create_response(state["message_id"], response))

    print(f"--- OFF TOPIC RESPONSE: {response} ---")

    # This node signifies the end of the workflow for this path.
    return {}


async def planner_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Generates a high-level plan based on the user's request."""

    llm = get_llm("planner")
    print("--- PLANNER: Generating a high-level plan ---")

    planner_prompt_template = ChatPromptTemplate.from_messages([planner_prompt])

    planner_chain = planner_prompt_template | llm | StrOutputParser()

    response = await planner_chain.ainvoke(
        {
            "request": state["request"],
            "tools": TOOL_DESCR,
            "critique": state.get("critic_feedback_plan", None),
        }
    )

    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"📝Plan: {extract_thought(response)} \n",
            )
        )

    plan_dict = extract_steps_from_plan(extract_action(response))
    print(f"Generated Plan: {plan_dict}")

    return {
        "plan": plan_dict,
        "current_step": 0,
        "revision_bug_count": 0,
        "critic_feedback_bug": {},
        "observer_feedback": {},
        "target_tool_in_step": "",
        "last_execution_error": None,
        "latest_tool_output": None,
    }


async def tool_planner_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Generates tool calls from the LLM based on the current plan step."""

    llm = get_llm("tool_planner")
    print("--- TOOL PLANNER: Generating tool calls ---")

    current_step = state["current_step"]
    current_task = state["plan"][current_step]
    tool_planner_prompt_template = ChatPromptTemplate.from_template(tool_planner_prompt)
    critic_feedback_bug = state.get("critic_feedback_bug", {})
    
    try:
        critiques_for_this_step = critic_feedback_bug.get(current_step)
        critiques_for_this_step = (
            critiques_for_this_step if critiques_for_this_step else None
        )
    except Exception as e:
        critiques_for_this_step = None
    last_critique = critiques_for_this_step[-1] if critiques_for_this_step else None
    target_tool_in_step = state.get("target_tool_in_step", None)
    
    tool_to_execute = state.get("tool_to_execute")
    if (
        not state.get("last_execution_error", None)
        and state.get("step_result", None) != LACK_OF_CONTENT
        and tool_to_execute
    ):
        if tool_to_execute["name"] not in [
            "playwright_get_visible_html",
            "playwright_get_visible_text",
            "playwright_evaluate",
        ]:
            last_critique = None

    tool_plan = ""
    tools = state.get("tools", [])
    if last_critique:
        match = re.search(r"Recommendation:\s*(.*)", last_critique)
        if match:
            tool_plan = match.group(1).strip()
    elif state.get("revision_bug_count", 0) < 2:
        tool_plan = current_task["PRIMARY"].strip()
        target_tool_in_step = tool_plan
    else:
        tool_plan = current_task["ALTERNATIVE"].strip()
        target_tool_in_step = tool_plan
    if not tool_plan:
        tool_plan = current_task.get("PRIMARY", "").strip()
        target_tool_in_step = target_tool_in_step or tool_plan
    tool_with_args = next((t for t in tools if t["name"] == tool_plan), None)
    

    llm_name = "coder" if tool_plan == "playwright_evaluate" else "tool_planner"
    llm = get_llm(llm_name)
    tool_chain = tool_planner_prompt_template | llm | StrOutputParser()
    response = await tool_chain.ainvoke(
        {
            "plan_step": current_task["STEP"] if not last_critique else None,
            "tool_with_args": str(tool_with_args.copy() if tool_with_args else {}),
            "critique": last_critique,
        }
    )

    print(response)

    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"--- \n 📑 Tool plan step {current_step}: {extract_thought(response)} \n",
            )
        )
    print(extract_thought(response))
    json_data = extract_json_block(extract_action(response))
    print(json_data)
    commands = [
        ToolCall(**(cmd or {}))
        for cmd in (json_data if isinstance(json_data, list) else [json_data])
        if isinstance(cmd, dict)
    ]

    return {"planned_tool_calls": commands, "target_tool_in_step": target_tool_in_step}


async def executor_node(
    state: GraphState, ws: WebSocket = None, session_state: SessionState = None
) -> dict:
    """Executes tool calls by sending requests over the websocket."""

    print("--- EXECUTOR: Executing tool calls ---")
    futures_map = session_state.futures_map
    if not ws or futures_map is None:
        return {"error_message": "WebSocket or futures_map not provided to executor."}

    commands_to_execute = state.get("planned_tool_calls", [])
    risky_tool_list = [
        "playwright_get_visible_html",
        "playwright_get_visible_text",
        "playwright_evaluate",
    ]

    if not commands_to_execute:
        print("[WARN] No commands to execute for this step.")
        return {"step_result": "success", "current_step": state["current_step"] + 1}

    revision_count = state.get("revision_bug_count", 0)
    success_messages = []
    was_risky_tool_used = False
    target_tool_in_step = state["target_tool_in_step"]

    try:
        tool_name = commands_to_execute[0].name
        
        tool_args = commands_to_execute[0].arguments
        

        if tool_name in risky_tool_list:
            was_risky_tool_used = True

        tool_call_id = str(uuid.uuid4())
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        futures_map[tool_call_id] = future

        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                tool=tool_name,
                args=tool_args,
                tool_call_id=tool_call_id,
            )
        )

        print(f"[Executor] Waiting on Future for ID {tool_call_id}")
        try:
            result = await future
        except ToolExecutionDeclinedError:
            print(
                f"[Executor] Execution declined by user for ID {tool_call_id}. Ending."
            )
            return {"step_result": "decline"}
        result = result.get("result", {}).get("result", {})
        
        if result.get("isError"):
            error_message = result["content"][0]["text"]
            failure_message = ToolMessage(
                content=f"Tool call failed: {error_message}",
                arguments=tool_args,
                name=tool_name,
                tool_call_id=tool_call_id,
            )
            step_result = (
                "param_failure" if tool_name in PARAM_CRITIC_TOOLS else "tool_failure"
            )
            print(
                f"[INFO] Routing to {'parameter' if step_result == 'param_failure' else 'tool'} critic due to failure in '{tool_name}'."
            )
            if ws:
                await ws.send_json(
                    create_response(
                        message_id=state["message_id"],
                        text =f" ❌ Tool execution failed \nError:{error_message}\n"
                    )
                )
            return {
                "revision_bug_count": revision_count + 1,
                "last_execution_error": failure_message,
                "step_result": step_result,
                "latest_tool_output": None,
                "tool_to_execute": {
                    "name": tool_name,
                    "arguments": tool_args,
                },
            }

        if target_tool_in_step == tool_name:
            revision_count = 0
        if tool_name == "playwright_evaluate":
            success_content = (
                result["content"][3]["text"]
                if result["content"]
                else "Success with no content."
            )
        else:
            success_content = (
                result["content"][0]["text"]
                if result["content"]
                else "Success with no content."
            )

        success_message = ToolMessage(
            content=f"Tool call succeeded: {success_content}",
            name=tool_name,
            tool_call_id=f"attempt_{revision_count}",
        )

        session_state.execution_success.append(
            {"name": tool_name, "arguments": tool_args}
        )
        success_messages.append(success_message)

        if tool_name == state["target_tool_in_step"] and not was_risky_tool_used:
            next_step = state["current_step"] + 1
        else:
            next_step = state["current_step"]
        if ws:
            await ws.send_json(
                create_response(
                    message_id=state["message_id"],
                    text =" ✅ Step succeeded \n"
                )
            )
        if next_step  >= len(state["plan"]):
            await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text ="---\n ✅ All steps completed successfully! 🎉 \n"
            )
        )

        return {
            "step_result": "success",
            "last_execution_error": None,
            "latest_tool_output": success_message,
            "current_step": next_step,
            "risky_tool_executed": was_risky_tool_used,
            "revision_bug_count": revision_count,
            "tool_to_execute": {
                "name": tool_name,
                "arguments": tool_args,
            },
        }

    except Exception as e:
        return {"error_message": f"A critical failure occurred in the executor: {e}"}


async def critic_tool_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Analyzes an error and provides a list of revised commands."""

    if state.get("revision_bug_count", 0) >= MAX_REVISIONS:
        return {}

    last_message = state.get("last_execution_error")
    if not last_message:
        return {}

    llm = get_llm("critic")

    

    print("--- CRITIC (BUG): Analyzing failed command ---")

    current_step = state.get("current_step", 0)
    current_task = state["plan"][current_step]

    critic_feedback_bug = state.get("critic_feedback_bug", {})

    critiques_for_this_step = (
        critic_feedback_bug.get(current_step, []) if critic_feedback_bug else None
    )
    previous_critique = critiques_for_this_step[-1] if critiques_for_this_step else None

    tool_to_execute = state.get("tool_to_execute", {})
    error_message = (
        f"Execution of tool '{tool_to_execute['name']}' "
        f"with arguments '{tool_to_execute['arguments']}' failed "
        f"with error: {last_message.content}"
    )

    # Define prompt
    critic_tool_prompt_template = ChatPromptTemplate.from_template(critic_tool_prompt)
    critic_chain = critic_tool_prompt_template | llm | StrOutputParser()

    response = await critic_chain.ainvoke(
        {
            "current_task": current_task["STEP"],
            "error_message": error_message,
            "previous_critique": previous_critique,
            "tools": custom_tool_definitions,
        }
    )
    
    response_action = extract_action(response)
    match = re.search(r"Recommendation:\s*(.*)", response_action)
    tool_plan = match.group(1).strip() if match else ""
    if tool_plan == "playwright_evaluate" and not previous_critique:
        match = re.search(
            r"Critique:\s*(.*?)\s*Recommendation:", response_action, re.DOTALL
        )
        if match:
            critique = match.group(1).strip()
        response_action = (
            critique
            + f'. Parameter: {"{'script': 'document.documentElement.outerHTML'}"}'
            + f". Recommendation: playwright_evaluate"
        )

    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"--- \n ❌ Critic: {extract_thought(response)} \n",
            )
        )

    print(f"--- CRITIQUE (BUG) GENERATED ---\n{response_action}")

    formatted_critique = f"{error_message}. {response_action}"
    updated_critiques = critic_feedback_bug.copy()
    
    updated_critiques.setdefault(current_step, []).append(formatted_critique)

    return {"critic_feedback_bug": updated_critiques}


async def critic_param_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Analyzes a parameter error and provides a critique."""
    print("--- CRITIC PARAM (BUG): Analyzing failed command ---")

    if state.get("revision_bug_count", 0) >= MAX_REVISIONS:
        return {}

    last_message = state.get("last_execution_error")
    tool_to_execute = state.get("tool_to_execute", {})

    llm = get_llm("critic")

    

    current_step = state.get("current_step", 0)

    current_task = state.get("plan", [])[current_step]

    critic_feedback_bug = state.get("critic_feedback_bug", {})
    critiques_for_this_step = (
        critic_feedback_bug.get(current_step, []) if critic_feedback_bug else None
    )

    if last_message:
        error_message = (
            f"Execution of tool '{tool_to_execute['name']}' "
            f"with arguments '{tool_to_execute['arguments']}' failed "
            f"with error: {last_message.content}"
        )
    else:
        error_message = (
            f"Execution of tool '{tool_to_execute['name']}' "
            f"with arguments '{tool_to_execute['arguments']}' "
            f"results in an incomplete extraction by omitting crucial off-screen content."
        )

    previous_critique = critiques_for_this_step[-1] if critiques_for_this_step else None

    critic_param_prompt_template = ChatPromptTemplate.from_template(critic_param_prompt)
    critic_chain = critic_param_prompt_template | llm | StrOutputParser()

    response = await critic_chain.ainvoke(
        {
            "current_task": current_task["STEP"],
            "error_message": error_message,
            "tool_to_execute": state.get("tool_to_execute", "unknown").get(
                "name", "unknown"
            ),
            "previous_critique": previous_critique,
        }
    )

    print(f"--- CRITIQUE (PARAM) GENERATED ---\n{response}", flush=True)

    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"--- \n ❌ Critic: {extract_thought(response)} \n",
            )
        )
    formatted_critique = f"{error_message}. {extract_action(response)}"
    updated_critiques = critic_feedback_bug.copy()
    updated_critiques.setdefault(current_step, []).append(formatted_critique)

    return {"critic_feedback_bug": updated_critiques}

async def critic_plan_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Reviews the overall plan, especially after repeated failures."""
    def parse_step(input_str: str) -> dict:
        result = {}
        for part in input_str.split("\n"):
            if ":" in part:
                key, value = part.split(":", 1)  # split only at the first colon
                result[key.strip()] = value.strip()
        return result
    if state.get("revision_plan_count", 0) >= MAX_REVISIONS:
        return {}
    
    last_message = state.get("last_execution_error")
    if not last_message:
        return {}
    
    llm = get_llm("critic")

    
    print("--- CRITIC (PLAN): Reviewing plan ---")
    current_step = state.get("current_step", 0)
    plan = state['plan']
    current_task = plan[current_step]
    critic_plan_prompt_template = ChatPromptTemplate.from_template(critic_plan_prompt)
    
    critic_feedback_plan = state.get("critic_feedback_plan", {})

    critiques_for_this_step = (
        critic_feedback_plan.get(current_step, []) if critic_feedback_plan else None
    )
    previous_critique = critiques_for_this_step[-1] if critiques_for_this_step else None
    
    error_message = (
        f"Execution of {current_task['STEP']} with tool '{current_task['PRIMARY']}' and alternative '{current_task['ALTERNATIVE']}' failed"
    )
    critic_chain = critic_plan_prompt_template | llm | StrOutputParser()
    response = await critic_chain.ainvoke(
        {
          
            "error_message": error_message,
            "previous_critique": previous_critique,
            "tools": TOOL_DESCR,
           
        }
    )

    print(f"--- CRITIQUE (PLAN) GENERATED ---\n{response}")

    response_action = extract_action(response)
    plan[current_step] = parse_step(response_action)
    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"--- \n ❌ Critic: {extract_thought(response)} \n",
            )
        )

    print(f"--- CRITIQUE (BUG) GENERATED ---\n{response_action}")

    formatted_critique = f"{error_message}. {response_action}"
    updated_critiques = critic_feedback_plan.copy()
    updated_critiques.setdefault(current_step, []).append(formatted_critique)

    return {
            "critic_feedback_plan": updated_critiques,
            "plan":plan
        }

async def observer_node(state: GraphState, ws: WebSocket = None) -> dict:
    """Analyzes the raw output from a risky tool and summarizes it."""

    llm = get_llm("observer")

    

    print("--- OBSERVER: Analyzing raw tool output ---")
    target_tool_in_step = state["target_tool_in_step"]
    current_step = state["current_step"]
    last_message = state.get("latest_tool_output")
    current_task = state["plan"][current_step]
    if not last_message:
        return {}

    website_content = last_message.content
    tool_name = last_message.name

    tools = state.get("tools", [])
    # Choose prompt and process input
    if tool_name in ["playwright_evaluate", "playwright_get_visible_html"]:
        website_content = extract_meaningful_html(
            tool_name=target_tool_in_step,
            html_content=website_content,
        )
        
        if not website_content:
            return {
                "risky_tool_executed": False,
                "step_result": LACK_OF_CONTENT,
            }
        
        website_content = extract_meaningful_text(
            requests=current_task["STEP"],
            html_content=website_content,
        )
        
        observer_prompt_template = ChatPromptTemplate.from_template(
            selector_html_prompt
        )
    else:
        observer_prompt_template = ChatPromptTemplate.from_template(
            selector_text_prompt
        )

    observer_chain = observer_prompt_template | llm | StrOutputParser()

    tool_with_args = next(
        (t for t in tools if t["name"] == target_tool_in_step),
        None,
    )

    response = await observer_chain.ainvoke(
        {
            "current_task": current_task["STEP"],
            "tool_with_args": tool_with_args,
            "content": website_content,
        }
    )
    if ws:
        await ws.send_json(
            create_response(
                message_id=state["message_id"],
                text=f"❌Critic: {extract_thought(response)} \n",
            )
        )
    critic_feedback_bug = state.get("critic_feedback_bug", {})
    updated_critiques = critic_feedback_bug.copy()
    updated_critiques.setdefault(current_step, []).append(extract_action(response))

    if tool_name == state["target_tool_in_step"]:
        next_step = state["current_step"] + 1
    else:
        next_step = state["current_step"]

    return {
        "risky_tool_executed": False,
        "current_step": next_step,
        "critic_feedback_bug": updated_critiques,
    }




# -----------------------------
# Graph Routing Logic
# -----------------------------
def route_after_supervisor(state: GraphState) -> str:
    """Routes after the supervisor's decision."""
    next_node = state.get("next_node")
    print(f"--- DECISION: Routing to {next_node}. ---")
    return next_node


def route_after_execution(state: GraphState) -> str:
    """Routes after an execution step."""
    step_result = state.get("step_result")
    if state["current_step"] >= len(state["plan"]):
        return END
    revision_count = state.get("revision_plan_count", 0)
    if revision_count >= MAX_REVISIONS:
        print(
            f"--- DECISION: Max plan revisions ({MAX_REVISIONS}) reached. Ending. ---"
        )
        return END
    revision_count = state.get("revision_bug_count", 0)
    if revision_count >= MAX_REVISIONS:
        print(
            f"--- DECISION: Max bug revisions ({MAX_REVISIONS}) reached. Routing to Plan Critic. ---"
        )
        return "critic_plan"
    
    if step_result == "param_failure":
        print("--- DECISION: Executor failed. Routing to Parameter Critic. ---")
        return "critic_param"
    if step_result == "tool_failure":
        print("--- DECISION: Executor failed. Routing to Tool Critic. ---")
        return "critic_tool"
    if state.get("risky_tool_executed"):
        print(
            "--- DECISION: Risky tool output needs analysis. Routing to Observer. ---"
        )
        return "observer"

    print(f"--- DECISION: Step successful. Continuing to plan next step. ---")
    state["last_execution_error"] = None
    state["planned_tool_calls"] = []

    return "tool_planner"


def route_after_observer(state: GraphState) -> str:
    """Routes after an observer step."""
    result = state["step_result"]
    if result == LACK_OF_CONTENT:
        return "critic_param"
    elif result == INEFFICIENT_GET:
        return "critic_tool"
    else:
        return "tool_planner"




