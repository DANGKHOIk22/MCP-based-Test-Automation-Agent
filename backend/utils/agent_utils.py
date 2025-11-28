import re
from graph_state import SessionState
import json
from fastapi import WebSocket
from typing import List, Dict, Union, Optional,Any
import json5
from bs4 import BeautifulSoup,Tag
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from prompt import semantic_matcher_prompt
from langchain_google_genai import ChatGoogleGenerativeAI
from bs4.element import Tag
from routers.model_routes import current_model
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


UI_TEXT_ATTRS = [
    "value",
    "id",
    "placeholder",
    "title",
    "alt",
    "aria-label",
    "label",
    "name"
]
HTML_TAGS = {
    'a', 'p', 'div', 'span', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'table', 'tr', 'td',
    'th', 'thead', 'tbody', 'form', 'input', 'button', 'select', 'option', 'textarea',
    'label', 'ul', 'ol', 'li', 'img', 'nav', 'header', 'footer', 'main', 'section', 'article'
}


# --- Helper Functions ---
def get_llm(task_type: str = "default") -> ChatGoogleGenerativeAI:
    """Get LLM instance based on task type."""
    
    if current_model["model"] == "version1":
        MODEL_CONFIG = {
            "supervisor": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "off_topic": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "planner": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "tool_planner": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "critic": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.1,
            },
            "observer": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "code": {
                "model": 'gemini-2.5-flash-lite',
                "temperature": 0.0,
            },

            "feedback": {
                "model": 'gemini-2.5-flash-lite',
                "temperature": 0.0,
            },

            "intent": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            }
        }
    else:
        MODEL_CONFIG = {
            "supervisor": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "off_topic": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "planner": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "tool_planner": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
            "critic": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.1,
            },
            "observer": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            },
             "code": {
                "model": 'gemini-2.5-flash-lite',
                "temperature": 0.0,
            },
            "feedback": {
                "model": 'gemini-2.5-flash-lite',
                "temperature": 0.0,
            },
            "intent": {
                "model": "gemini-2.5-flash-lite",
                "temperature": 0.0,
            }
        }
    
    config = MODEL_CONFIG.get(task_type, MODEL_CONFIG["planner"])

    return ChatGoogleGenerativeAI(
        model=config["model"],
        temperature=config["temperature"],
    )

def extract_revised_code(review_result: str, fallback_code: str) -> str:
    revised_section_match = re.search(r"\*\*Revised Code:\*\*\s*```(?:\w+)?\s*([\s\S]+?)```", review_result)
    if revised_section_match:
        return revised_section_match.group(1).strip()
    return fallback_code

async def extract_interaction_selectors(code: str, feedback: str, flag: int, input_tags: str, click_tags: str, select_tags: str, hover_tags: str, drag_tags: str, drop_tags: str, upload_tags: str, task_type: str, message_id: str, ws: WebSocket = None, session_state: SessionState = None) -> dict:
    """
    Extracts selectors for fill/type, click, select, hover, drag and drop, upload file actions with token-optimized output.
    """

    MAX_TAGS = 20  
    ALLOWED_ATTRS = ["id", "class", "name", "type", "aria-label", "role", "href", "placeholder", "title"]

    def has_fill_action(text: str) -> bool:
        fill_keywords = [".fill(", ".type(", "fill", "type", "input", "search", "enter text", "type in"]
        return any(keyword in text.lower() for keyword in fill_keywords)

    def has_click_action(text: str) -> bool:
        click_keywords = [".click(", "click", "button", "link", "submit", "press"]
        return any(keyword in text.lower() for keyword in click_keywords)

    def has_select_action(text: str) -> bool:
        select_keywords = [".select(", "select", "dropdown", "choose", "option"]
        return any(keyword in text.lower() for keyword in select_keywords)

    def has_hover_action(text: str) -> bool:
        hover_keywords = [".hover(", "hover", "mouse over", "tooltip"]
        return any(keyword in text.lower() for keyword in hover_keywords)

    def has_drag_action(text: str) -> bool:
        drag_keywords = [".drag(", "drag", "move", "reorder"]
        return any(keyword in text.lower() for keyword in drag_keywords)

    def has_drop_action(text: str) -> bool:
        drop_keywords = [".drop(", "drop", "release", "place"]
        return any(keyword in text.lower() for keyword in drop_keywords)
    
    def has_upload_action(text: str) -> bool:
        upload_keywords = ["upload", "file", "set_input_files(", "setinputfiles(", "set"]
        return any(keyword in text.lower() for keyword in upload_keywords)

    def serialize_tag(tag):
        if tag.name == "select":
            return str(tag)

        attrs = {}
        for k, v in tag.attrs.items():
            if k in ALLOWED_ATTRS:
                if isinstance(v, list):
                    v = " ".join(v)
                attrs[k] = v
        attr_str = " ".join(f'{k}="{v}"' for k, v in attrs.items())
        return f"<{tag.name}{' ' + attr_str if attr_str else ''}>"

    def filter_useful(tags):
        seen = set()
        filtered = []
        for tag in tags:
            if any(hidden in str(tag).lower() for hidden in ["display:none", "hidden", 'aria-hidden="true"', 'type="hidden"']):
                continue
            st = serialize_tag(tag)
            if st not in seen:
                seen.add(st)
                filtered.append(st)
        return filtered[:MAX_TAGS]

    # print(f"FLAG {flag}")

    if flag == 0:
        if task_type in ["review", "transfer"]:
            text_to_analyze = code
            text_to_check = code
        else:
            text_to_analyze = feedback
            text_to_check = feedback
    else:
        text_to_analyze = code
        text_to_check = feedback

    needs_fill = has_fill_action(text_to_check)
    needs_click = has_click_action(text_to_check)
    needs_select = has_select_action(text_to_check)
    needs_hover = has_hover_action(text_to_check)
    needs_drag = has_drag_action(text_to_check)
    needs_drop = has_drop_action(text_to_check)
    needs_upload = has_upload_action(text_to_check)

    old_url_match = re.findall(r"https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s'\"<>\)\]\},]*)?", text_to_analyze)
    old_url = old_url_match[0].rstrip("/") if old_url_match else None
    url = old_url

    if flag == 1:
        new_url_match = re.findall(r"https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}(?:/[^\s'\"<>\)\]\},]*)?", feedback)
        new_url_match = [u.rstrip("/") for u in new_url_match]
        for candidate in new_url_match:
            if candidate != old_url:
                url = candidate
                break

    if not (needs_fill or needs_click or needs_select or needs_hover or needs_drag or needs_drop or needs_upload):
        return {"input_tags": input_tags, "click_tags": click_tags, "select_tags": select_tags, "hover_tags": hover_tags, "drag_tags": drag_tags, "drop_tags": drop_tags, "upload_tags": upload_tags}
    
    # print(f"CODE: {text_to_analyze}")
    # print(f"URL: {url}")
    # print(f"NEED FILL: {needs_fill}")
    # print(f"NEED CLICK: {needs_click}")
    # print(f"NEED SELECT: {needs_select}")
    # print(f"NEED HOVER: {needs_hover}")
    # print(f"NEED DRAG: {needs_drag}")
    # print(f"NEED DROP: {needs_drop}")
    # print(f"NEED UPLOAD: {needs_upload}")

    if (url == old_url):
        if not (
            (needs_fill and not input_tags)
            or (needs_click and not click_tags)
            or (needs_select and not select_tags)
            or (needs_hover and not hover_tags)
            or (needs_drag and not drag_tags)
            or (needs_drop and not drop_tags)
            or (needs_upload and not upload_tags)
        ):
            return {
                "input_tags": input_tags,
                "click_tags": click_tags,
                "select_tags": select_tags,
                "hover_tags": hover_tags,
                "drag_tags": drag_tags,
                "drop_tags": drop_tags,
                "upload_tags": upload_tags,
            }


    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.265 Safari/537.36"
    )

    driver = webdriver.Chrome(options=chrome_options)

    driver.get(url)

    html_content = driver.page_source

    driver.quit()

    # print(f"HTML Content: {html_content}")

    html = html_content.replace('\\"', '"').replace("\\'", "'")

    html = re.sub(r'(\w+)\"=', r'\1="', html)
    html = re.sub(r'(\w+)\"', r'\1"', html)

    html = html.replace("\\", "")

    soup = BeautifulSoup(html, "html.parser")

    # fill
    new_input_tags = "\n".join(filter_useful(soup.find_all(["input", "textarea"]))) if needs_fill else input_tags

    # click
    new_click_tags = "\n".join(filter_useful(
        soup.find_all("button") + 
        soup.find_all("a", href=True) + 
        soup.find_all(attrs={"role": ["button", "link"]}) + 
        soup.find_all(attrs={"onclick": True})
    )) if needs_click else click_tags

    # select
    new_select_tags = "\n".join(filter_useful(soup.find_all("select"))) if needs_select else select_tags

    # hover
    new_hover_tags = "\n".join(filter_useful(
        soup.find_all("a", attrs={"title": True}) +
        soup.find_all("a", attrs={"id": True}) +
        soup.find_all("a", href=True) +
        soup.find_all("button", attrs={"id": True}) +
        soup.find_all("div", attrs={"id": True, "role": ["button", "link"]})
    )) if needs_hover else hover_tags

    # drag
    new_drag_tags = "\n".join(filter_useful(
        soup.find_all(attrs={"draggable": "true"}) +
        soup.find_all(attrs={"ondragover": True}) +
        soup.find_all(id=re.compile("drag", re.I)) +  
        [
            el for el in soup.find_all(id=True, class_=True)
            if any(re.search("drag", cls, re.I) for cls in el.get("class", []))
        ]  
    )) if needs_drag else drag_tags

    # drop
    new_drop_tags = "\n".join(filter_useful(
        soup.find_all(attrs={"ondrop": True}) +
        soup.find_all(id=re.compile("drop", re.I)) +  
        [
            el for el in soup.find_all(id=True, class_=True)
            if any(re.search("drop", cls, re.I) for cls in el.get("class", []))
        ]  
    )) if needs_drop else drop_tags

    # upload
    new_upload_tags = "\n".join(filter_useful(
        soup.find_all("input", attrs={"type": "file"})
    )) if needs_upload else upload_tags

    print(f"INPUT TAGS: {new_input_tags}")
    print(f"CLICK TAGS: {new_click_tags}")
    print(f"SELECT TAGS: {new_select_tags}")
    print(f"HOVER TAGS: {new_hover_tags}")
    print(f"DRAG TAGS: {new_drag_tags}")
    print(f"DROP TAGS: {new_drop_tags}")
    print(f"UPLOAD TAGS: {new_upload_tags}")

    return {
        "input_tags": new_input_tags,
        "click_tags": new_click_tags,
        "select_tags": new_select_tags,
        "hover_tags": new_hover_tags,
        "drag_tags": new_drag_tags,
        "drop_tags": new_drop_tags,
        "upload_tags": new_upload_tags
    }


def is_reflection_passed(reflection: str) -> bool:
    score_match = re.search(r"🏆\s*Score:\s*-\s*(\d+)\s*/\s*10", reflection)

    score = int(score_match.group(1)) if score_match else 6

    return score >= 6

def extract_thought(text: str) -> str | None:
    """Extracts the inner content between <thinking>...</thinking>."""
    m = re.search(r"<thinking>\s*(.*?)\s*</thinking>", text, flags=re.DOTALL)
    if not m:
        return text 
    inner = m.group(1).strip() 
    # remove line breaks
    return inner  or text 


def extract_action(text: str) -> Optional[str]:
    """
    Extracts the text that comes after </thinking>.
    """
    _before, sep, after = text.partition("</thinking>")
    if not sep:
        return text
    after = after.strip()
    return after or text



def create_response(message_id:str = None,text: str= None, tool: str= None, args: dict= {}, tool_call_id:str=None,is_final:bool = False,model: str = "Ollama",headless:bool = False,code:str =None):
    if tool :
        if headless:
            tool_content = {
            "tool": tool,
            "args": args,
            "config": {
                "headless": True
               }
            }
            return {
                "message_id": message_id,
                "text": text,
                "codegen_headless": [{"content": json.dumps(tool_content, indent=4), "fileName": tool}],
                "tool_call_id": tool_call_id,
                "model": model,
                "is_final": is_final,
            }
        else:
            tool_content = {
            "tool": tool,
            "args": args
            }

            return {

                "message_id": message_id,
                "text": text,
                "codegen": [{"content": json.dumps(tool_content, indent=4), "fileName": tool}],
                "tool_call_id": tool_call_id,
                "model": model,
                "is_final": is_final,
            }
        
    else:
        if code:
            return {
                "message_id": message_id,
                "text": text,
                "model": model,
                "is_final" :is_final,
                "code" : {"content": code, "fileName": 'auto_test.js'}
            }
        else:
            return {
                "message_id": message_id,
                "text": text,
                "model": model,
                "is_final" :is_final,
                
        }

def extract_steps_from_plan(plan_str: str) -> Dict[int, Dict[str, Any]]:
    plan_dict = {}

    search_area = plan_str
    if "</think>" in plan_str:
        search_area = plan_str.split("</think>")[-1]

    match = re.search(r"\[PLAN_START\](.*?)\[PLAN_END\]", search_area, re.DOTALL)
    if not match:
        return {}
    plan_content = match.group(1).strip()

    step_blocks = re.split(r'\n(?=\d+\.\s*STEP:)', plan_content)
    step_counter = 0  
    for block in step_blocks:
        block = block.strip()
        if not block:
            continue

        step_data = {}
        for line in block.split('\n'):
            cleaned_line = re.sub(r"^\d+\.\s*", "", line.strip())

            if ':' in cleaned_line:
                key, value = cleaned_line.split(':', 1)
                key = key.strip().upper()
                value = value.strip()

                if key == "ALTERNATIVE":
                    # remove inline comments like "(...)" and keep as plain string
                    value_no_comments = re.sub(r'\s*\([^)]*\)', '', value).strip()
                    step_data[key] = value_no_comments
                else:
                    step_data[key] = value

        if "STEP" in step_data and "PRIMARY" in step_data:
            plan_dict[step_counter] = step_data
            step_counter += 1

    return plan_dict




def extract_json_block(text_with_json: str) -> Union[Dict, List, None]:
    """
    Extracts and parses a JSON block (inside ```json ... ``` or raw JSON) 
    from a text that may contain <thinking>...</thinking>.
    """
    content_to_parse = text_with_json

    # Strip everything before the closing </thinking> if present
    think_end_pos = content_to_parse.rfind('</thinking>')
    if think_end_pos != -1:
        content_to_parse = content_to_parse[think_end_pos + len('</thinking>'):]

    content_to_parse = content_to_parse.strip()

    # Try to match fenced code block
    match = re.search(r"```json\s*([\s\S]*?)\s*```", content_to_parse, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        json_str = content_to_parse

    json_str = json_str.strip()

    # Remove accidental language markers or leftover backticks
    json_str = re.sub(r"^(json|javascript|js|JSON)\s*\n", "", json_str, flags=re.IGNORECASE)
    json_str = re.sub(r"^`+|`+$", "", json_str)

    try:
        return json5.loads(json_str)
    except Exception as e:
        print("PARSE ERROR:", e)
        print("DEBUG RAW JSON STRING:", repr(json_str))
        return None





def _clean_text(s: str) -> str:
    # keep only letters/numbers/spaces; lowercased
    s = re.sub(r"[^A-Za-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()

def extract_ui_text(node):
    # # If given an HTML string like "<select ...>", parse it to a Tag
    # if isinstance(node, str) and "<" in node and ">" in node:
    #     soup = BeautifulSoup(node, "html.parser")
    #     node = soup.find(True) or node  # first real tag, else leave as string

    # If still a plain string, just clean it (no attribute names will be added)
    if not isinstance(node, Tag):
        return _clean_text(str(node))

    parts = []

    # Only pull values from allowed attributes
    for attr in UI_TEXT_ATTRS:
        if node.has_attr(attr):
            val = node.get(attr)
            if val:
                if isinstance(val, (list, tuple)):
                    parts.extend(str(v) for v in val if v)
                else:
                    parts.append(str(val))

    # Visible inner text
    txt = node.get_text(" ", strip=True)
    if txt:
        parts.append(txt)

    return _clean_text(" ".join(parts))

def extract_meaningful_html(tool_name: str, html_content: str) -> list:
    soup = BeautifulSoup(html_content, 'html.parser')

    if tool_name == 'playwright_fill':
        fillable_elements = soup.find_all(
            lambda tag: tag.name in ['input', 'textarea'] or tag.has_attr('contenteditable')
        )
        return fillable_elements
    
    elif tool_name == 'playwright_select':
        selectable_elements = []
        for select in soup.find_all('select'):
            # Build just the <select ...> opening tag (no children)
            attrs = " ".join(f'{k}="{v}"' for k, v in select.attrs.items())
            parent_tag = f"<select {attrs}>" if attrs else "<select>"
            selectable_elements.append(parent_tag)

            # Add each child option separately
            for option in select.find_all('option'):
                selectable_elements.append("   " + str(option))
        return selectable_elements
    
    elif tool_name == 'playwright_upload_file':
        upload_elements = soup.find_all('input', {'type': 'file'})
        return upload_elements
    
    elif tool_name == 'playwright_click':
        clickable_elements = soup.find_all(
            lambda tag: (
                tag.name in ['button', 'a', 'label'] or
                (tag.name == 'input' and tag.attrs.get('type') in ['submit', 'button']) or
                (tag.name in ['div', 'span'] and tag.has_attr('onclick'))
            )
        )
        return clickable_elements
    
    elif tool_name == 'playwright_hover':
        tags_to_hover = ['div', 'a', 'li', 'img', 'button', 'span']
        hoverable_elements = soup.find_all(tags_to_hover)
        return  hoverable_elements
    
    elif tool_name == 'playwright_drag':
        target_classes = {
            'draggable', 'drag-item', 'task', 'card', 'handle',
            'drop-area', 'dropzone', 'target', 'column', 'bucket', 'list', 'container'
        }
        drag_drop_elements = soup.find_all(
            lambda tag: (
                any(c in target_classes for c in tag.get('class', [])) or
                tag.get('draggable') == 'true' or
                tag.has_attr('ondrop') or
                tag.has_attr('ondragover')
            )
        )
        return  drag_drop_elements
    
    elif tool_name == 'playwright_switch_and_click_tab':
        new_tab_elements = soup.find_all(
            lambda tag: (
                # Find tags with target="_blank"
                tag.get('target') == '_blank' or
                # Find tags with onclick="window.open(...)"
                (tag.has_attr('onclick') and 'window.open' in tag['onclick'])
            )
        )
        return  new_tab_elements
        
    else:
        # Original logic for other tools
        tags_to_remove = ['script', 'style', 'link', 'meta', 'svg', 'path', 'header', 'footer', 'nav']
        for tag in soup(tags_to_remove):
            tag.decompose()

        if soup.body:
            return str(soup.body)
        else:
            return str(soup)

def clean_html(raw_html: str) -> str:
    html = raw_html.replace('\\"', '"').replace("\\'", "'")

    html = re.sub(r'(\w+)\"=', r'\1="', html)
    html = re.sub(r'(\w+)\"', r'\1"', html)

    html = html.replace("\\", "")

    soup = BeautifulSoup(html, "html.parser")
    return soup.prettify()
    
def filter_similar_words(request: str, words_dict: dict) -> dict:
    semantic_matcher_prompt_template = ChatPromptTemplate.from_template(semantic_matcher_prompt)
    
    output_parser = StrOutputParser()
    filter_chain = semantic_matcher_prompt_template | llm | output_parser
    
    response = filter_chain.invoke({
            "request": request,
            "words_dict": words_dict
           
        })
    response_action = extract_action(response)
    response = re.sub(r"^```json\s*|\s*```$", "", response_action.strip(), flags=re.DOTALL)
    
    return json.loads(response)

def extract_meaningful_text(requests: str, html_content:list) -> str:
    #print("-----------------html_content-------------------",html_content)
    #soup = BeautifulSoup(html_content, "html.parser")
    
    # Return the first tag found
    all_tags_objects =  html_content.copy()
    if not all_tags_objects :
        return "" 
    meaningful_html_list = []
    all_texts_objects = []
    
    for tag_obj in all_tags_objects:
        # normalize input to a string (handles Tag objects, bytes, None, etc.)
        if tag_obj is None:
            continue
        if isinstance(tag_obj, (bytes, bytearray)):
            html = tag_obj.decode("utf-8", errors="ignore")
        else:
            html = str(tag_obj)

        try:
            soup = BeautifulSoup(html, "html.parser")     # use the alias
        except Exception as e:
            print("Parse skipped:", type(tag_obj), repr(tag_obj)[:120], e)
            continue
        print("--------soup--------",soup)
        tag = soup.find(True)   
       
        if tag and tag.name == "select":
            meaningful_html_list.append(tag)
        
        all_texts_objects.append(extract_ui_text(tag))
    all_texts_objects = {str(i): word for i, word in enumerate(all_texts_objects)}
    all_texts_objects = filter_similar_words(request=requests,words_dict=all_texts_objects)
    print("------------all_texts_objects----------",all_texts_objects)
    for idx,_ in all_texts_objects.items():
        meaningful_html_list.append(all_tags_objects[int(idx)])
    
    if meaningful_html_list:
        return  '\n'.join(clean_html(str(tag)) for tag in meaningful_html_list)
    else:
        return  '\n'.join(clean_html(str(tag)) for tag in all_tags_objects)