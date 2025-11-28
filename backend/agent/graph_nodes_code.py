import re
from fastapi import WebSocket
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser

from prompt.prompt_code import (
    review_prompt, 
    transfer_prompt, 
    feedback_prompt, 
    reflection_prompt, 
    generate_prompt,
    intent_prompt
)

from graph_state import (
    GraphState,
    SessionState
)

from utils.agent_utils import (
    create_response,
    get_llm,
    extract_interaction_selectors,
    extract_revised_code,
    is_reflection_passed
)

MAX_REVISIONS = 4

# --- Routing based on task type ---
async def route_task_type_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    intent_parser = JsonOutputParser()
    llm_intent = get_llm("intent")
    intent_chain = intent_prompt | llm_intent | intent_parser
    parsed = await intent_chain.ainvoke({"message": state["request"]})

    if session_state:
        session_state.task_type = parsed["task_type"]
        session_state.input_code = state["input_code"] if state["input_code"] else parsed["input_code"]
        session_state.target_language = parsed.get("target_language", "")
        session_state.user_prompt = parsed.get("user_prompt", "")

    return {
        "task_type": parsed["task_type"],
        "input_code": state["input_code"] if state["input_code"] else parsed["input_code"],
        "target_language": parsed.get("target_language", ""),
        "user_prompt": parsed.get("user_prompt", "")
    }

async def review_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text="🧐 CODE REVIEW: Reviewing code\n"))
        print("🧐 CODE REVIEW: Reviewing code\n")

    # Detect language from input code
    def detect_language(code: str) -> str:
        if "import {" in code and "from '@playwright/test'" in code:
            return "typescript"
        elif "from playwright.sync_api import" in code or "from playwright.async_api import" in code:
            return "python"
        elif "async (" in code and "await page." in code:
            return "typescript"  # Likely TypeScript/JavaScript
        elif "def " in code or "import " in code:
            return "python"
        else:
            return "typescript"  # Default fallback

    llm_code = get_llm("code")
    chain = review_prompt | llm_code | StrOutputParser()
    print("User_feedback: ", state["user_feedback"])

    revision_code_count = state["revision_code_count"]
    input_tags = state["input_tags"]
    click_tags = state["click_tags"]
    select_tags = state["select_tags"]
    hover_tags = state["hover_tags"]
    drag_tags = state["drag_tags"]
    drop_tags = state["drop_tags"]
    upload_tags = state["upload_tags"]

    if revision_code_count == 0:
        if(state["checking"]) == 0:
            selectors = await extract_interaction_selectors(state["input_code"], state["user_feedback"][-1], 0, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
            input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]

        
        if(state["task_type"] == "review"):
            input_code = state["input_code"]
        elif(state["task_type"] == "transfer"):
            input_code = state["transfer_code"]
        elif(state["task_type"] == "generate"):
            input_code = state["generated_code"]

        language = detect_language(input_code)
        language_hint = "typescript" if language == "typescript" else "python"


        review_result = await chain.ainvoke({ 
            "input_code": input_code,
            "instructions": state["instructions"],
            "input_tags": input_tags if input_tags else None,
            "click_tags": click_tags if click_tags else None,
            "select_tags": select_tags if select_tags else None,
            "hover_tags": hover_tags if hover_tags else None,
            "drag_tags": drag_tags if drag_tags else None,
            "drop_tags": drop_tags if drop_tags else None,
            "upload_tags": upload_tags if upload_tags else None,
            "language_hint": language_hint
        })
    else:
        language = detect_language(state["revision_code"])
        language_hint = "typescript" if language == "typescript" else "python"

        print(f"Instructions: {state['instructions']}")
        print(f"Input Code: {state['revision_code']}")

        review_result = await chain.ainvoke({ 
            "input_code": state["revision_code"],
            "instructions": state["instructions"],
            "input_tags": input_tags if input_tags else None,
            "click_tags": click_tags if click_tags else None,
            "select_tags": select_tags if select_tags else None,
            "hover_tags": hover_tags if hover_tags else None,
            "drag_tags": drag_tags if drag_tags else None,
            "drop_tags": drop_tags if drop_tags else None,
            "upload_tags": upload_tags if upload_tags else None,
            "language_hint": language_hint
        })

    revision = extract_revised_code(review_result, state["input_code"])

    cleaned_review_result = re.sub(
        r"\*\*Revised Code:\*\*\s*```(?:\w+)?\s*([\s\S]+?)```",
        "",
        review_result
    ).strip()

    task_type = state["task_type"]
    if (task_type == "transfer" or task_type == "generate") and state["revision_code_count"] == 0:
        task_type = "review"

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text=f"{cleaned_review_result}\n\n", code=revision))
        # print(review_result)

    if session_state:
        session_state.revision_code = revision
        session_state.revision_code_count += 1
        session_state.input_tags = input_tags
        session_state.click_tags = click_tags
        session_state.select_tags = select_tags
        session_state.hover_tags = hover_tags
        session_state.drag_tags = drag_tags
        session_state.drop_tags = drop_tags
        session_state.upload_tags = upload_tags
        session_state.task_type = task_type

    return {
        "revision_code": revision,
        "revision_code_count": state["revision_code_count"] + 1,
        "input_tags": input_tags,
        "click_tags": click_tags,
        "select_tags": select_tags,
        "hover_tags": hover_tags,
        "drag_tags": drag_tags,
        "drop_tags": drop_tags,
        "upload_tags": upload_tags,
        "task_type": task_type
    }

async def transfer_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text="🔀 CODE TRANSFER: Transferring code\n"))
        print("🔀 CODE TRANSFER: Transferring code\n")

    llm_code = get_llm("code")
    chain = transfer_prompt | llm_code | StrOutputParser()
    translation = await chain.ainvoke({
        "input_code": state["input_code"] if state["revision_code_count"] == 0 else state["revision_code"],
        "target_language": state["target_language"]
    })

    transferred_code = re.findall(r"```(?:\w+)?\s*([\s\S]*?)```", translation)
    selectors = await extract_interaction_selectors(state["input_code"], state["user_feedback"][-1], 0, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
    input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], code=transferred_code[0].strip() if transferred_code else state["input_code"]))
    
    if session_state:
        session_state.transfer_code = transferred_code[0].strip() if transferred_code else state["input_code"]
        session_state.input_code = transferred_code[0].strip() if transferred_code else state["input_code"]
        session_state.instructions = f"Transfer the code to the {state['target_language']} language"
        session_state.input_tags = input_tags
        session_state.click_tags = click_tags
        session_state.select_tags = select_tags
        session_state.hover_tags = hover_tags
        session_state.drag_tags = drag_tags
        session_state.drop_tags = drop_tags
        session_state.upload_tags = upload_tags
        session_state.checking = 1

    return {
        "transfer_code": transferred_code[0].strip() if transferred_code else state["input_code"],
        "input_code": transferred_code[0].strip() if transferred_code else state["input_code"],
        "instructions": f"Transfer the code to the {state['target_language']} language",
        "input_tags": input_tags,
        "click_tags": click_tags,
        "select_tags": select_tags,
        "hover_tags": hover_tags,
        "drag_tags": drag_tags,
        "drop_tags": drop_tags,
        "upload_tags": upload_tags,
        "checking": 1
    }

async def generate_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text="⚙️ CODE GENERATE: Generating code\n"))
        print("⚙️ CODE GENERATE: Generating code\n")

    selectors = await extract_interaction_selectors("", state["user_prompt"], 0, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
    input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]

    # Interpreter user prompt
    llm_feedback = get_llm("feedback")
    interpreter_chain = feedback_prompt | llm_feedback | StrOutputParser()

    interpreted_feedback = await interpreter_chain.ainvoke({
        "feedback": state["user_prompt"],
        "input_code": "",
        "input_tags": input_tags if input_tags else None,
        "click_tags": click_tags if click_tags else None,
        "select_tags": select_tags if select_tags else None,
        "hover_tags": hover_tags if hover_tags else None,
        "drag_tags": drag_tags if drag_tags else None,
        "drop_tags": drop_tags if drop_tags else None,
        "upload_tags": upload_tags if upload_tags else None
    })

    msg = (
        f"💬 CHECK USER PROMPT\n"
        f"{interpreted_feedback}\n"
    )

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text=msg))
        print(msg)

    match = re.search(r"📜 Instructions:\n((?:- .+\n?)*)", interpreted_feedback)
    if match:
        instructions = match.group(1).strip()
    else:
        instructions = ""

    llm_code = get_llm("code")
    chain = generate_prompt | llm_code | StrOutputParser()
    generation_result = await chain.ainvoke({
        "target_language": state["target_language"],
        "instructions": instructions,
        "input_tags": input_tags if input_tags else None,
        "click_tags": click_tags if click_tags else None,
        "select_tags": select_tags if select_tags else None,
        "hover_tags": hover_tags if hover_tags else None,
        "drag_tags": drag_tags if drag_tags else None,
        "drop_tags": drop_tags if drop_tags else None,
        "upload_tags": upload_tags if upload_tags else None
    })

    print(f"Generation Result: {generation_result}")

    generated_code = re.findall(r"```(?:\w+)?\s*([\s\S]*?)```", generation_result)

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], code=generated_code[0].strip() if generated_code else state["input_code"]))
        print(msg)

    if session_state:
        session_state.generated_code = generated_code[0].strip() if generated_code else state["input_code"]
        session_state.input_code = generated_code[0].strip() if generated_code else state["input_code"]
        session_state.instructions = instructions
        session_state.input_tags = input_tags
        session_state.click_tags = click_tags
        session_state.select_tags = select_tags
        session_state.hover_tags = hover_tags
        session_state.drag_tags = drag_tags
        session_state.drop_tags = drop_tags
        session_state.upload_tags = upload_tags
        session_state.checking = 1


    return {
        "generated_code": generated_code[0].strip() if generated_code else state["input_code"],
        "input_code": generated_code[0].strip() if generated_code else state["input_code"],
        "instructions": instructions,
        "input_tags": input_tags,
        "click_tags": click_tags,
        "select_tags": select_tags,
        "hover_tags": hover_tags,
        "drag_tags": drag_tags,
        "drop_tags": drop_tags,
        "upload_tags": upload_tags,
        "checking": 1,
    }

async def feedback_interpreter_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if not state["user_feedback"]:
        return {}

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text="💬 FEEDBACK INTERPRETER: Interpreting feedback\n"))
        print("💬 FEEDBACK INTERPRETER: Interpreting feedback\n")

    if(state["revision_code_count"] == 0):
        if(state["task_type"] == "transfer"):
            selectors = await extract_interaction_selectors(state["transfer_code"], state["user_feedback"][-1], 1, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
            input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]
        else:
            selectors = await extract_interaction_selectors(state["generated_code"], state["user_feedback"][-1], 1, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
            input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]
            # print(click_tags)
    else:
        selectors = await extract_interaction_selectors(state["revision_code"], state["user_feedback"][-1], 1, state["input_tags"], state["click_tags"], state["select_tags"], state["hover_tags"], state["drag_tags"], state["drop_tags"], state["upload_tags"], state["task_type"], state["message_id"], ws, session_state)
        input_tags, click_tags, select_tags, hover_tags, drag_tags, drop_tags, upload_tags = selectors["input_tags"], selectors["click_tags"], selectors["select_tags"], selectors["hover_tags"], selectors["drag_tags"], selectors["drop_tags"], selectors["upload_tags"]

    llm_feedback = get_llm("code")
    chain = feedback_prompt | llm_feedback | StrOutputParser()

    interpreted_feedback = await chain.ainvoke({
        "feedback": state["user_feedback"][-1],
        "input_code": state["input_code"] if state["revision_code_count"] == 0 else state["revision_code"],
        "input_tags": input_tags if input_tags else None,
        "click_tags": click_tags if click_tags else None,
        "select_tags": select_tags if select_tags else None,
        "hover_tags": hover_tags if hover_tags else None,
        "drag_tags": drag_tags if drag_tags else None,
        "drop_tags": drop_tags if drop_tags else None,
        "upload_tags": upload_tags if upload_tags else None
    })
    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text=f"{interpreted_feedback}\n\n"))
        print(f"Feedback: {interpreted_feedback}\n")

    match = re.search(r"📜 Instructions:\n((?:- .+\n?)*)", interpreted_feedback)
    if match:
        instructions = match.group(1).strip()
    else:
        instructions = ""

    if session_state:
        session_state.feedback = interpreted_feedback
        session_state.instructions = instructions
        session_state.input_tags = input_tags
        session_state.click_tags = click_tags
        session_state.select_tags = select_tags
        session_state.hover_tags = hover_tags
        session_state.drag_tags = drag_tags
        session_state.drop_tags = drop_tags
        session_state.upload_tags = upload_tags

    return {"feedback": [interpreted_feedback], "instructions": instructions, "input_tags": input_tags, "click_tags": click_tags, "select_tags": select_tags, "hover_tags": hover_tags, "drag_tags": drag_tags, "drop_tags": drop_tags, "upload_tags": upload_tags}

async def reflection_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text="🔍 REFLECTION NODE: Analyzing revisions"))
        print("🔍 REFLECTION NODE: Analyzing revisions")

    llm_code = get_llm("code")
    chain = reflection_prompt | llm_code | StrOutputParser()

    if(state["task_type"] == "review"):
        revised_code = state["revision_code"]
    elif(state["task_type"] == "transfer"):
        revised_code = state["transfer_code"]
    elif(state["task_type"] == "generate"):
        revised_code = state["generated_code"]


    reflection_result = await chain.ainvoke({
        "revised_code": revised_code,
        "instructions": state["instructions"],
        "input_tags": state["input_tags"] if state["input_tags"] else None,
        "click_tags": state["click_tags"] if state["click_tags"] else None,
        "select_tags": state["select_tags"] if state["select_tags"] else None,
        "hover_tags": state["hover_tags"] if state["hover_tags"] else None,
        "drag_tags": state["drag_tags"] if state["drag_tags"] else None,
        "drop_tags": state["drop_tags"] if state["drop_tags"] else None,
        "upload_tags": state["upload_tags"] if state["upload_tags"] else None
    })

    msg = (
        f"\n📊 REFLECTION RESULT\n"
        f"{reflection_result}\n\n"
    )

    if ws:
        await ws.send_json(create_response(message_id=state["message_id"], text=msg))
    else:
        print(msg)

    if session_state:
        session_state.reflection = reflection_result

    return {
        "reflection": reflection_result
    }


async def route_after_check_node(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    if state["task_type"] == "review":
        if state["revision_code_count"] < MAX_REVISIONS:
            if not is_reflection_passed(state["reflection"]):
                msg = (
                    "⚠️ CODE QUALITY LOW OR INSTRUCTIONS NOT MET\n"
                    "Please provide your feedback to improve the code:"
                )
                if ws:
                    await ws.send_json(create_response(
                        message_id=state["message_id"], text=msg, is_final=True
                    ))
                
                if session_state:
                    session_state.awaiting = "feedback"

                return {"next": "end", "awaiting": "feedback"}
            else:
                if ws:
                    await ws.send_json(create_response(
                        message_id=state["message_id"],
                        text="Do you want to review the code again? (yes/no)",
                        is_final=True
                    ))
                
                if session_state:
                    session_state.awaiting = "review_decision"

                return {"next": "end", "awaiting": "review_decision"}
        else:
            msg = f"🚫 REACHED MAXIMUM REVISION {MAX_REVISIONS}\nTHE FINAL CODE IS:"
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"], text=msg,
                    code=state["revision_code"], is_final=True
                ))

            return {"next": "end"}

    elif state["task_type"] == "transfer":
        if not is_reflection_passed(state["reflection"]):
            msg = (
                "⚠️ CODE QUALITY LOW OR INSTRUCTIONS NOT MET\n"
                "Please provide your feedback to improve the code:"
            )
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"], text=msg, is_final=True
                ))
            if session_state:
                session_state.awaiting = "feedback"

            return {"next": "end", "awaiting": "feedback"}
        else:
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"],
                    text="Do you want to review the transferred code? (yes/no)",
                    is_final=True
                ))
            if session_state:
                session_state.awaiting = "review_decision"

            return {"next": "end", "awaiting": "review_decision"}

    else:  
        if not is_reflection_passed(state["reflection"]):
            msg = (
                "⚠️ CODE QUALITY LOW OR INSTRUCTIONS NOT MET\n"
                "Please provide your feedback to improve the code:"
            )
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"], text=msg, is_final=True
                ))
            if session_state:
                session_state.awaiting = "feedback"

            return {"next": "end", "awaiting": "feedback"}
        else:
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"],
                    text="Do you want to review the generated code? (yes/no)",
                    is_final=True
                ))
            if session_state:
                session_state.awaiting = "review_decision"

            return {"next": "end", "awaiting": "review_decision"}


async def wait_for_user_input(state: GraphState, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    user_input = state["request"].strip().lower()
    awaiting = state.get("awaiting")

    print(f"--- USER INPUT: {user_input} ---")
    print(f"--- AWAITING: {awaiting} ---")

    if awaiting == "feedback":
        new_user_feedback = state.get("user_feedback", [])
        new_user_feedback.append(user_input)

        if session_state:
            session_state.user_feedback = new_user_feedback

        return {"next": "feedback_interpreter", "user_feedback": new_user_feedback}

    elif awaiting == "review_decision":
        if user_input == "yes":
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"],
                    text="🔁 DECISION: Review code again\nPlease provide your feedback:",
                    is_final=True
                ))

            if session_state:
                session_state.awaiting = "feedback"

            return {"next": "end", "awaiting": "feedback"}
        elif user_input == "no":
            msg = "🎉 CODE REVIEWED SUCCESSFULLY"
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"],
                    text=msg, is_final=True
                ))
            if session_state:
                session_state.awaiting = "end"

            return {"next": "end", "awaiting": "end"}
        else:
            if ws:
                await ws.send_json(create_response(
                    message_id=state["message_id"],
                    text="⚠️ Invalid input. Please type 'yes' or 'no'.",
                    is_final=True
                ))
            if session_state:
                session_state.awaiting = "review_decision"

            return {"next": "end", "awaiting": "review_decision"}


async def code_analysis(state: GraphState, ws: WebSocket = None) -> str:
    if state["task_type"] == "review":
        return "review_code"
    elif state["task_type"] == "transfer":
        return "transfer_code"
    elif state["task_type"] == "generate":
        return "generate_code"
    else:
        raise ValueError(f"Invalid task type: {state['task_type']}")