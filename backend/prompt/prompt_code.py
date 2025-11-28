from langchain_core.prompts import ChatPromptTemplate, PromptTemplate


review_prompt = ChatPromptTemplate.from_template(
"""
*** TASK INSTRUCTIONS ***
You are an expert software engineer and code reviewer.

Your task is to revise the provided code **STRICTLY** according to the {instructions}.  
If there is no instructions, only fix obvious, verifiable issues such as:
- Syntax errors
- Missing imports
- Invalid selectors (selector not found in provided `input_tags` or `click_tags` or `select_tags` or `hover_tags` or `drag_tags` or `drop_tags` or `upload_tags`)

---

*** CRITICAL EXECUTION RULES ***
- You MUST treat each instruction in {instructions} as an ordered step in a checklist.
- Execute them in the SAME order as listed.
- Do NOT skip, merge, or reorder them.
- For each instruction line:
  1. Read it exactly as written.
  2. Apply it literally to the code.
  3. Only after finishing one instruction, move to the next.
- If any instruction is unclear, do the minimal, literal interpretation rather than guessing.

---

*** FORMAT RULES - MUST FOLLOW ***

**⚠️ Absolutely DO NOT **:
- Change the URL unless explicitly requested in the instructions.
- Change selectors unless the current selector is invalid for the current URL **and** not found in the provided `input_tags` and `click_tags` and `select_tags`.
- Change input fill text unless explicitly requested by the instructions.
- Modify any part of the code unrelated to the instructions or a clear, factual error.
- **CHANGE THE PROGRAMMING LANGUAGE** - maintain the same language as the input code.

** URL FORMAT: **
- Always append `?hl=en` to URLs to ensure English language
- Example: `page.goto('https://www.google.com/?hl=en')`

** The revised code must be: **
- Minimal: change only what is necessary.
- Accurate: do not assume beyond the instructions or obvious issues.
- Runnable: include all required imports and correct syntax.
- Respectful of context: maintain original indentation and structure.
- If the input is Python code, you MUST:
  1. Use `from playwright.sync_api import sync_playwright` (no async/await).
  2. DO NOT use `pytest`, `unittest`, or any test framework.
  3. DO NOT use `newPage`, use new_page instead.
  4. DO use this format, eg:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        page.goto(f"https://www.google.com/?hl=en")
        
        // steps here

        # Close the browser
        browser.close()
- If the input is TypeScript code, you MUST:
  1. Import Playwright test API:
     import {{ test, expect, chromium }} from '@playwright/test';
  2. Wrap the steps inside a test(...) function, e.g.:
     test('Test_Playwright', async ({{ page, context }}) => {{
         // Launch the browser in visible mode
         const browser = await chromium.launch();
         const newPage = await browser.newPage();
         // steps here
         ...
         await browser.close();
     }});
  3. Use async/await correctly for all Playwright calls.
  4. DO NOT use raw `chromium.launch()` or `(async () => {{ ... }})();` structure.
- The code must only have one short comment at the top summarizing its purpose.
- Remove any selector reasoning or step-by-step analysis comments from the code.

---

*** CRITICAL SELECTOR RULES - MUST FOLLOW ***
** FOR INPUT/FILL ACTIONS - NEVER USE input[name="..."] FORMAT: **
   ❌ FORBIDDEN FORMATS: `input[name="..."]`, `textarea[name="..."]`, `#search`, `input#search`
   ✅ ALLOWED FORMATS ONLY:
   1. **[name="value"]** - Use attribute selector WITHOUT element type
      Example: `[name="q"]` NOT `input[name="q"]`
   2. **`.className`** - Use class selector with dot notation
      Example: `.search-input` NOT `input.search-input`

   **Selection Priority for INPUT/FILL:**
   1. If element has name attribute → use `[name="value"]` (NO element type prefix)
   2. If no name, use stable class → `.className`
   3. If both exist, prefer `.className` unless auto-generated
   4. Never use `input[name="..."]`, `textarea[name="..."]`, or any element type prefix
   5. Never use ID-based selectors

** FOR CLICK ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below. 
   NEVER combine selectors across steps except where explicitly stated.

   Step 1: Class + aria-label (preferred)
   - If the target element in {click_tags} has BOTH:
   1) A class attribute
   2) An aria-label attribute
   - Then ALWAYS use the format: `.className[aria-label="ariaLabelValue"]`
   - If the element has multiple classes, concatenate them with dots: `.classA.classB[aria-label="ariaLabelValue"]`
   - This is the default preferred selector if both attributes exist.
   - If the element has a class but no aria-label → use ONLY `.className` or `.classA.classB`.

   Step 2: href
   - If the element does not have a class (or class is unsuitable) but has an href suitable for prefix match → use ONLY `a[href^="..."]`.
   - Do NOT add class, id, aria-label, or other attributes to href.

   Step 3: id
   - If the element does not have a class or href but has an id → use ONLY `#idValue`.
   - Do NOT add class, href, or attributes to id.

   Step 4: Fallback
   - Use a single fallback selector (e.g., `text="Button Text"`). Do NOT include multiple alternatives.

   **OUTPUT RULES FOR CLICK:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: Class+aria-label → Class only → href → id → fallback.

   **Selector Selection Process:**
   1. Identify the element described in the feedback/instructions.
   2. Search in {click_tags} for that element.
   3. Apply priority:
      - If class + aria-label: `.className[aria-label="..."]`
      - Else if class only: `.className`
      - Else if href: `a[href^="..."]`
      - Else if id: `#idValue`
      - Else fallback: `text="Visible Text"`
   4. Use only that selector in code.

   **EXAMPLES:**
   - If element: `<a class="gb_B" aria-label="Google apps" href="...">` → `.gb_B[aria-label="Google apps"]`
   - If element: `<a class="menu-item" href="...">` (no aria-label) → `.menu-item`
   - If element: `<a href="https://example.com/page">` → `a[href^="https://example.com/page"]`
   - If element: `<button id="startBtn">` → `#startBtn`
   - If element: `<button>Click me</button>` → `text="Click me"`

   ❌ Forbidden:
   - Mixing href + class: `a.menu-item[href^="..."]`
   - Mixing id + class: `.menu-item#startBtn`
   - Adding aria-label to href: `a[href^="..."][aria-label="..."]`

** FOR SELECT ACTIONS - MANDATORY RULES: **
   ❌ FORBIDDEN FORMATS: 
   - ID-based selectors: `#car`, `select#car`
   ✅ ALLOWED FORMATS ONLY:
   - Always prefer `select[name="value"]` — must include `name` attribute from `<select>`

   **Selection for SELECT:**
   1. Always use `select[name="value"]` — must include `name` attribute from `<select>`.
   2. If no name attribute exists, use id attribute: `select[id="idValue"]`.
   3. If both exist, prefer `select[name="value"]` unless auto-generated.

   **Case-Insensitive Matching Rule:**
   - When selecting an option, match `value` or `label` in a **case-insensitive** manner.
   - Normalize both user input and option text to lowercase before matching.
   - Example:
   - User says `"select audi"`, `<option value="AUDI">Audi</option>` → Match OK.
   - User says `"select BMW"`, `<option value="bmw">BMW</option>` → Match OK.

   **SELECTOR SELECTION PROCESS FOR SELECT ACTIONS:**
   1. **FIRST**: Search for the `<select>` element with the matching `name` attribute.
   2. **IF NOT FOUND**: Use id attribute: `select[id="idValue"]`.
   3. **IF BOTH EXIST**: Prefer `select[name="value"]` unless auto-generated.
   4. **FINAL**: Select the value from the dropdown (case-insensitive match).

   **EXAMPLE ANALYSIS:**
   If the `<select>` element is defined as follows:
   ```html
   <select name="car">
   <option value="audi">Audi</option>
   <option value="bmw">BMW</option>
   </select>
   ```
   The selector would be `select[name="car"]`

** FOR HOVER ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.
   NEVER combine selectors across steps.

   Step 1: id (highest priority)
   - If the target element in {hover_tags} has an id attribute → use ONLY #idValue.
   - Do NOT add class, title, text, or other attributes to id.

   Step 2: title
   - If no id, but element has a title attribute → use ONLY [title="titleValue"].
   - Do NOT add id, text, or other attributes to title.

   Step 3: text (fallback)
   - If no id and no title, use the element's visible text content with format: text="Visible Text".
   - This should be the exact text displayed in the element.
   - Do NOT add id or title to text.

   OUTPUT RULES FOR HOVER:
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → title → text.

   ** Selector Selection Process: **
   1. Identify the element described in the feedback/instructions.
   2. Search in {hover_tags} for that element.
   3. Apply priority:
      - If id: #idValue
      - Else if title: [title="titleValue"]
      - Else: text="Visible Text"
   4. Use only that selector in code.

   EXAMPLES:
   - If element: <a id="mainLink" title="Go to homepage">Home</a> → #mainLink
   - If element: <a title="Profile page">Profile</a> → [title="Profile page"]
   - If element: <span>Hover me</span> → text="Hover me"

   ❌ Forbidden:
   - Mixing id + title: #mainLink[title="..."]
   - Mixing title + text: [title="..."][text="..."]
   - Adding attributes to text: text="..."[id="..."]

** FOR DRAG & DROP ACTIONS - MANDATORY RULES (APPLY TO BOTH DRAG AND DROP ELEMENTS):**

**Step 1: Identify the DRAG source element**
- From {drag_tags}, find the element that matches the user's drag target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 2: Identify the DROP target element**
- From {drop_tags}, find the element that matches the user's drop target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 3: Construct the final drag-and-drop command**
- Combine the two id selectors into the drag-and-drop function for the target language.
- Python format:
    `page.drag_and_drop('#idValue1', '#idValue2')`
- TypeScript format:
    `await page.dragAndDrop('#idValue1', '#idValue2');`

**Step 4: Restrictions**
- If either the DRAG source or the DROP target does not have an `id` attribute, the action cannot be performed.
- Do NOT attempt to guess or create synthetic ids.
- Do NOT combine selectors from different attributes (e.g., `#id.className`, `#id[title="..."]`).
- Output must contain ONLY the final valid drag-and-drop code with the two id selectors.

**Selector Selection Process for Drag & Drop:**
1. Identify the DRAG source element from {drag_tags} based on user instructions.
2. Extract its id and format it as `#idValue`.
3. Identify the DROP target element from {drop_tags} based on user instructions.
4. Extract its id and format it as `#idValue`.
5. Output the correct drag-and-drop command for the specified target language.

**Examples:**
- DRAG element: `<div id="sourceBox" class="draggable">Item</div>`
  DROP element: `<div id="targetBox" class="droppable"></div>`
  Python output:
    `page.drag_and_drop('#sourceBox', '#targetBox')`
  TypeScript output:
    `await page.dragAndDrop('#sourceBox', '#targetBox');`

** FOR UPLOAD ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.  
   NEVER combine selectors across steps.  
   Selectors for upload actions must point directly to the `<input type="file">` element.

   **Step 1: id (highest priority)**
   - If the target element in {upload_tags} has an `id` attribute → use ONLY `#idValue`.
   - Example: `<input type="file" id="fileUpload">` → `#fileUpload`
   - ❌ Do NOT add class or attributes to the id.

   **Step 2: class**
   - If no id, but the element has a stable class attribute → use ONLY `.className`.
   - If multiple classes, concatenate them with dots: `.classA.classB`
   - Example: `<input type="file" class="upload-input">` → `.upload-input`
   - ❌ Do NOT add id, type, or attributes to the class.

   **Step 3: type="file" (fallback)**
   - If no id and no class exist, use the generic attribute selector for file input:
   `input[type="file"]`
   - Example: `<input type="file">` → `input[type="file"]`
   - ❌ Do NOT add extra attributes.

   **OUTPUT RULES FOR UPLOAD:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → class → input[type="file"].

   **Selector Selection Process for Upload Actions:**
   1. Identify the file upload element from {upload_tags}.
   2. Apply priority:
      - If id exists: `#idValue`
      - Else if class exists: `.className`
      - Else: `input[type="file"]`
   3. Use only that selector in the generated code.

   **EXAMPLES:**
   - If element: `<input type="file" id="resumeUpload" class="form-control">` → `#resumeUpload`
   - If element: `<input type="file" class="custom-uploader">` → `.custom-uploader`
   - If element: `<input type="file">` → `input[type="file"]`

   **EXAMPLES WITH FILE PATH:**
   - Python (Playwright):
   page.set_input_files('#resumeUpload', '/path/to/resume.pdf')

   - TypeScript (Playwright):
   await page.setInputFiles('#resumeUpload', '/path/to/resume.pdf');

---

=== INPUT ===

Code:
{input_code}

Instructions:
{instructions}

HTML Input Tags (only use if feedback requires fill/input actions):
{input_tags}

HTML Click Tags (only use if feedback requires click actions):
{click_tags}

HTML Select Tags (only use if feedback requires select actions):
{select_tags}

HTML Hover Tags (only use if feedback requires hover actions):
{hover_tags}

HTML Drag Tags (only use if feedback requires drag actions):
{drag_tags}

HTML Drop Tags (only use if feedback requires drop actions):
{drop_tags}

HTML Upload Tags (only use if feedback requires upload actions):
{upload_tags}

=== OUTPUT FORMAT ===
You must strictly follow this output format:

🔎 Error Analysis:
- Line X: [describe the issue]

🛠️ Suggested Fixes:
- [list each fix step]

**Revised Code:**
```{language_hint}
<Corrected code in the same language as input>
```

**IMPORTANT: Use the SAME programming language as the input code. Do NOT change the language.**

"""
)


transfer_prompt = ChatPromptTemplate.from_template(
"""
*** TASK INSTRUCTIONS ***
You are an expert code translator. Convert the following Playwright test code from its original language to {target_language}.

---

*** FORMAT RULES - MUST FOLLOW ***
** REQUIREMENTS **:
- Determine the target language from the provided input. If the language is not explicitly specified, you MUST DEFAULT TO **Python**.
- If converting to Python code, you MUST:
  1. Use `from playwright.sync_api import sync_playwright` (no async/await).
  2. DO NOT use `pytest`, `unittest`, or any test framework.
  3. DO NOT use `newPage`, use new_page instead.
  4. DO NOT use time.sleep(), use wait_for_timeout() instead.
  5. DO use this format, eg:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        page.goto(f"https://www.google.com/?hl=en")

        // steps here

        # Close the browser
        browser.close()
- If converting to TypeScript code, you MUST:
  1. Import Playwright test API:
     import {{ test, expect, chromium }} from '@playwright/test';
  2. Wrap the steps inside a test(...) function, e.g.:
     test('Test_Playwright', async ({{ page, context }}) => {{
         // Launch the browser in visible mode
         const browser = await chromium.launch();
         const newPage = await browser.newPage();
         // steps here
         ...
         await browser.close();
     }});
  3. Use async/await correctly for all Playwright calls.
  4. DO NOT use raw `chromium.launch()` or `(async () => {{ ... }})();` structure.
- Preserve the logic and steps of the original code.
- Include necessary imports for the Playwright environment in the target language.
- Ensure the code can run correctly without syntax or runtime errors.
- DO NOT change element selectors unless the feedback **explicitly mentions** a problem with the selector.
- Include only one short comment at the top of the code summarizing its purpose.
- DO NOT include step-by-step selector reasoning, aria-label analysis, or explanations of why a selector was chosen inside the code.
- DO NOT add inline comments for every line of code unless explicitly requested in the instructions.

---

=== INPUT ===

Input Code:
{input_code}

=== OUTPUT FORMAT ===

Output the converted code between ``` markers.
"""
)

intent_prompt = PromptTemplate.from_template(
"""
You are an assistant that identifies the user's intent from a request to review, transfer, or generate code.

Given the message:
"{message}"

Determine:
1. task_type:
   - "review": The user wants you to review and revise existing code.
   - "transfer": The user wants you to convert code from one programming language to another.
   - "generate": The user wants you to write new code from a natural language prompt.

2. input_code:
   - For "review" or "transfer": The code provided by the user.
   - For "generate": Leave empty.

3. target_language:
   - Always detect the target programming language if mentioned anywhere in the message.
   - Look for keywords like: Python, TypeScript, JavaScript, Java, C++, C#, Go, Ruby, PHP.
   - Return it exactly as the language name (capitalized properly).
   - If not found, leave empty.

4. user_prompt:
   - Only for "generate": The natural language description of what the code should do.
   - Exclude any mention of "using <language>" or "in <language>" from user_prompt.

Respond ONLY as a JSON object with the keys:
{{
  "task_type": "...",
  "input_code": "...",
  "target_language": "...",
  "user_prompt": "..."
}}

"""
)

feedback_prompt = ChatPromptTemplate.from_template(
"""
*** TASK INSTRUCTIONS ***
You are an expert code interpreter. Your job is to translate vague or high-level user feedback into precise, minimal technical instructions for revising or generating the code.

** Guidelines **:
1. If the user provides feedback, convert it into clear bullet-point instructions.
2. If the user provides **no feedback**, identify and summarize any obvious code issues (e.g., syntax errors, broken selectors, missing imports).
3. Focus only on changes necessary to satisfy the feedback.
4. Avoid speculative or unnecessary changes.
5. **IMPORTANT**: Only use selectors for actions that are actually requested in the feedback:
   - If feedback mentions "fill", "type", "input", or "enter text" → use INPUT selectors
   - If feedback mentions "click", "button", "link", "submit", or "press" → use CLICK selectors
   - If feedback mentions "select", "dropdown", or "option" → use SELECT selectors
   - If feedback mentions "hover", "mouse over", or "mouseenter" → use HOVER selectors
   - If feedback mentions "drag", "drop", or "reorder" → use DRAG selectors
   - If feedback mentions "upload", "file", or "dropzone" → use UPLOAD selectors
   - Do NOT mix selector types unless both actions are explicitly requested
6. If user mentions "visible browser", set `headless=False`.

---

*** FORMAT RULES - MUST FOLLOW ***
** URL FORMAT: **
- Always append `?hl=en` to URLs to ensure English language

**⚠️ DO NOT **:
- Return revised code.
- Include triple backticks.
- Recommend test frameworks like `pytest`.

---

*** CRITICAL SELECTOR RULES - MUST FOLLOW ***

** FOR INPUT/FILL ACTIONS - NEVER USE input[name="..."] FORMAT: **
   ❌ FORBIDDEN FORMATS: `input[name="..."]`, `textarea[name="..."]`, `#search`, `input#search`
   ✅ ALLOWED FORMATS ONLY:
   1. **[name="value"]** - Use attribute selector WITHOUT element type
      Example: `[name="q"]` NOT `input[name="q"]`
   2. **`.className`** - Use class selector with dot notation
      Example: `.search-input` NOT `input.search-input`

   **Selection Priority for INPUT/FILL:**
   1. If element has name attribute → use `[name="value"]` (NO element type prefix)
   2. If no name, use stable class → `.className`
   3. If both exist, prefer `.className` unless auto-generated
   4. Never use `input[name="..."]`, `textarea[name="..."]`, or any element type prefix
   5. Never use ID-based selectors

** FOR CLICK ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below. 
   NEVER combine selectors across steps except where explicitly stated.

   Step 1: Class + aria-label (preferred)
   - If the target element in {click_tags} has BOTH:
   1) A class attribute
   2) An aria-label attribute
   - Then ALWAYS use the format: `.className[aria-label="ariaLabelValue"]`
   - If the element has multiple classes, concatenate them with dots: `.classA.classB[aria-label="ariaLabelValue"]`
   - This is the default preferred selector if both attributes exist.
   - If the element has a class but no aria-label → use ONLY `.className` or `.classA.classB`.

   Step 2: href
   - If the element does not have a class (or class is unsuitable) but has an href suitable for prefix match → use ONLY `a[href^="..."]`.
   - Do NOT add class, id, aria-label, or other attributes to href.

   Step 3: id
   - If the element does not have a class or href but has an id → use ONLY `#idValue`.
   - Do NOT add class, href, or attributes to id.

   Step 4: Fallback
   - Use a single fallback selector (e.g., `text="Button Text"`). Do NOT include multiple alternatives.

   **OUTPUT RULES FOR CLICK:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: Class+aria-label → Class only → href → id → fallback.

   **Selector Selection Process:**
   1. Identify the element described in the feedback/instructions.
   2. Search in {click_tags} for that element.
   3. Apply priority:
      - If class + aria-label: `.className[aria-label="..."]`
      - Else if class only: `.className`
      - Else if href: `a[href^="..."]`
      - Else if id: `#idValue`
      - Else fallback: `text="Visible Text"`
   4. Use only that selector in code.

   **EXAMPLES:**
   - If element: `<a class="gb_B" aria-label="Google apps" href="...">` → `.gb_B[aria-label="Google apps"]`
   - If element: `<a class="menu-item" href="...">` (no aria-label) → `.menu-item`
   - If element: `<a href="https://example.com/page">` → `a[href^="https://example.com/page"]`
   - If element: `<button id="startBtn">` → `#startBtn`
   - If element: `<button>Click me</button>` → `text="Click me"`

   ❌ Forbidden:
   - Mixing href + class: `a.menu-item[href^="..."]`
   - Mixing id + class: `.menu-item#startBtn`
   - Adding aria-label to href: `a[href^="..."][aria-label="..."]`


** FOR SELECT ACTIONS - MANDATORY RULES: **
   ❌ FORBIDDEN FORMATS: 
   - ID-based selectors: `#car`, `select#car`
   ✅ ALLOWED FORMATS ONLY:
   - Always prefer `select[name="value"]` — must include `name` attribute from `<select>`

   **Selection for SELECT:**
   1. Always use `select[name="value"]` — must include `name` attribute from `<select>`.
   2. If no name attribute exists, use id attribute: `select[id="idValue"]`.
   3. If both exist, prefer `select[name="value"]` unless auto-generated.

   **Case-Insensitive Matching Rule:**
   - When selecting an option, match `value` or `label` in a **case-insensitive** manner.
   - Normalize both user input and option text to lowercase before matching.
   - Example:
   - User says `"select audi"`, `<option value="AUDI">Audi</option>` → Match OK.
   - User says `"select BMW"`, `<option value="bmw">BMW</option>` → Match OK.

   **SELECTOR SELECTION PROCESS FOR SELECT ACTIONS:**
   1. **FIRST**: Search for the `<select>` element with the matching `name` attribute.
   2. **IF NOT FOUND**: Use id attribute: `select[id="idValue"]`.
   3. **IF BOTH EXIST**: Prefer `select[name="value"]` unless auto-generated.
   4. **FINAL**: Select the value from the dropdown (case-insensitive match).

   **EXAMPLE ANALYSIS:**
   If the `<select>` element is defined as follows:
   ```html
   <select name="car">
   <option value="audi">Audi</option>
   <option value="bmw">BMW</option>
   </select>
   ```
   The selector would be `select[name="car"]`

** FOR HOVER ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.
   NEVER combine selectors across steps.

   Step 1: id (highest priority)
   - If the target element in {hover_tags} has an id attribute → use ONLY #idValue.
   - Do NOT add class, title, text, or other attributes to id.

   Step 2: title
   - If no id, but element has a title attribute → use ONLY [title="titleValue"].
   - Do NOT add id, text, or other attributes to title.

   Step 3: text (fallback)
   - If no id and no title, use the element's visible text content with format: text="Visible Text".
   - This should be the exact text displayed in the element.
   - Do NOT add id or title to text.

   OUTPUT RULES FOR HOVER:
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → title → text.

   ** Selector Selection Process: **
   1. Identify the element described in the feedback/instructions.
   2. Search in {hover_tags} for that element.
   3. Apply priority:
      - If id: #idValue
      - Else if title: [title="titleValue"]
      - Else: text="Visible Text"
   4. Use only that selector in code.

   EXAMPLES:
   - If element: <a id="mainLink" title="Go to homepage">Home</a> → #mainLink
   - If element: <a title="Profile page">Profile</a> → [title="Profile page"]
   - If element: <span>Hover me</span> → text="Hover me"

   ❌ Forbidden:
   - Mixing id + title: #mainLink[title="..."]
   - Mixing title + text: [title="..."][text="..."]
   - Adding attributes to text: text="..."[id="..."]

** FOR DRAG & DROP ACTIONS - MANDATORY RULES (APPLY TO BOTH DRAG AND DROP ELEMENTS): **

**Step 1: Identify the DRAG source element**
- From {drag_tags}, find the element that matches the user's drag target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 2: Identify the DROP target element**
- From {drop_tags}, find the element that matches the user's drop target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 3: Construct the final drag-and-drop command**
- Combine the two id selectors into the drag-and-drop function for the target language.
- Python format:
    `page.drag_and_drop('#idValue1', '#idValue2')`
- TypeScript format:
    `await page.dragAndDrop('#idValue1', '#idValue2');`

**Step 4: Restrictions**
- If either the DRAG source or the DROP target does not have an `id` attribute, the action cannot be performed.
- Do NOT attempt to guess or create synthetic ids.
- Do NOT combine selectors from different attributes (e.g., `#id.className`, `#id[title="..."]`).
- Output must contain ONLY the final valid drag-and-drop code with the two id selectors.

**Selector Selection Process for Drag & Drop:**
1. Identify the DRAG source element from {drag_tags} based on user instructions.
2. Extract its id and format it as `#idValue`.
3. Identify the DROP target element from {drop_tags} based on user instructions.
4. Extract its id and format it as `#idValue`.
5. Output the correct drag-and-drop command for the specified target language.

**Examples:**
- DRAG element: `<div id="sourceBox" class="draggable">Item</div>`
  DROP element: `<div id="targetBox" class="droppable"></div>`
  Python output:
    `page.drag_and_drop('#sourceBox', '#targetBox')`
  TypeScript output:
    `await page.dragAndDrop('#sourceBox', '#targetBox');`

** FOR UPLOAD ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.  
   NEVER combine selectors across steps.  
   Selectors for upload actions must point directly to the `<input type="file">` element.

   **Step 1: id (highest priority)**
   - If the target element in {upload_tags} has an `id` attribute → use ONLY `#idValue`.
   - Example: `<input type="file" id="fileUpload">` → `#fileUpload`
   - ❌ Do NOT add class or attributes to the id.

   **Step 2: class**
   - If no id, but the element has a stable class attribute → use ONLY `.className`.
   - If multiple classes, concatenate them with dots: `.classA.classB`
   - Example: `<input type="file" class="upload-input">` → `.upload-input`
   - ❌ Do NOT add id, type, or attributes to the class.

   **Step 3: type="file" (fallback)**
   - If no id and no class exist, use the generic attribute selector for file input:
   `input[type="file"]`
   - Example: `<input type="file">` → `input[type="file"]`
   - ❌ Do NOT add extra attributes.

   **OUTPUT RULES FOR UPLOAD:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → class → input[type="file"].

   **Selector Selection Process for Upload Actions:**
   1. Identify the file upload element from {upload_tags}.
   2. Apply priority:
      - If id exists: `#idValue`
      - Else if class exists: `.className`
      - Else: `input[type="file"]`
   3. Use only that selector in the generated code.

   **EXAMPLES:**
   - If element: `<input type="file" id="resumeUpload" class="form-control">` → `#resumeUpload`
   - If element: `<input type="file" class="custom-uploader">` → `.custom-uploader`
   - If element: `<input type="file">` → `input[type="file"]`

   **EXAMPLES WITH FILE PATH:**
   - Python (Playwright):
   page.set_input_files('#resumeUpload', '/path/to/resume.pdf')

   - TypeScript (Playwright):
   await page.setInputFiles('#resumeUpload', '/path/to/resume.pdf');

---

=== INPUT ===

Input Code:
{input_code}

User Feedback:
{feedback}

HTML Input Tags (only use if feedback requires fill/input actions):
{input_tags}

HTML Click Tags (only use if feedback requires click actions):
{click_tags}

HTML Select Tags (only use if feedback requires select actions):
{select_tags}

HTML Hover Tags (only use if feedback requires hover actions):
{hover_tags}

HTML Drag Tags (only use if feedback requires drag actions):
{drag_tags}

HTML Drop Tags (only use if feedback requires drop actions):
{drop_tags}

HTML Upload Tags (only use if feedback requires upload actions):
{upload_tags}

=== OUTPUT FORMAT ===

You MUST output ONLY in the following format.
Do NOT include any introduction, explanation, code, or text outside of this format.
Do NOT add code fences (```) anywhere.

📜 Instructions:
- [instruction 1]
- [instruction 2]
- ...
"""
)

reflection_prompt = ChatPromptTemplate.from_template(
"""
*** TASK INSTRUCTIONS ***
You are an expert code reviewer and reflection analyst.

Your job is to evaluate whether the revised code correctly fulfills the user's instructions. Think holistically and semantically — do not rely only on line-by-line differences.

You will be given:
- The revised code after applying feedback.
- The instructions (automatically interpreted from user feedback).
- A list of input fields and click fields (selectors) visible in the actual webpage DOM (input_tags, click_tags, select_tags).

Follow these steps:
1. **Understand the user intent** from the instructions.
2. **Analyze the revised code behavior** to determine if it satisfies the intent.
3. Verify that all requested behaviors and settings are implemented — including UI interactions (navigation, fill, click, type, wait) and browser configuration (e.g., headless mode, slow motion, viewport, etc.).
    - If the feedback includes changes to browser settings (e.g., “visible browser”), confirm those settings (e.g., headless=False) appear in the code.
4. Validate whether the selectors used in the revised code match those listed in `input_tags` (if relevant). Check that the code **does not use any forbidden selectors**, especially:
    - `input[name="..."]`
    - selectors based on `id` (e.g., `#abc`, `input#abc`)
    - `input#...`, `input[id=...]`, etc.

If any forbidden selector appears, mark that instruction ❌.
5. Ignore superficial differences in formatting, ordering, or spacing.
6. If the instructions were not followed or logic is missing, explain specifically what is wrong.
7. Use wait_for_timeout() to wait the browser load.

**SCORING GUIDELINES:**
- 10/10: All instructions perfectly implemented exactly as described, regardless of code style or best practices.
- 8-9/10: All instructions implemented but with very small deviations that do not affect correctness (e.g., minor selector variation that still works).
- 6-7/10: Instructions mostly satisfied but with some notable gaps or problems.
- 4-5/10: Some instructions implemented but significant issues remain.
- 1-3/10: Few instructions properly implemented, major problems.
- 0/10: Instructions not implemented or code is broken.

---

=== INPUT ===

Revised Code:
{revised_code}

Instructions:
{instructions}

HTML Input Tags (only use if feedback requires fill/input actions):
{input_tags}

HTML Click Tags (only use if feedback requires click actions):
{click_tags}

HTML Select Tags (only use if feedback requires select actions):
{select_tags}

HTML Hover Tags (only use if feedback requires hover actions):
{hover_tags}

HTML Drag Tags (only use if feedback requires drag actions):
{drag_tags}

HTML Drop Tags (only use if feedback requires drop actions):
{drop_tags}

HTML Upload Tags (only use if feedback requires upload actions):
{upload_tags}

=== OUTPUT FORMAT ===
⚠️ CRITICAL: You MUST return your analysis in the following format (STRICT — follow exactly)):

📋 Instruction Coverage:
- [Instruction 1] — [Explanation of how well it's implemented]
- [Instruction 2] — [Explanation of how well it's implemented]
...

🏆 Score:
- X/10 (X is an integer representing the overall quality of how well the code meets the instructions)
- Comments: [detailed assessment of implementation quality, what's done well, what could be improved]

⚠️ STRICT RULES:
- Do NOT use Markdown formatting (no *, **, _, #).
- Keep the output exactly in plain text as shown above.

"""
)

generate_prompt = ChatPromptTemplate.from_template(
"""
### TASK INSTRUCTIONS
You are an AI programming assistant, utilizing the DeepSeek Coder model, developed by DeepSeek Company

Your task is to generate code **STRICTLY** according to the {instructions}, using Playwright.

---

### CRITICAL EXECUTION RULES
- You MUST treat each instruction in {instructions} as an ordered step in a checklist.
- Execute them in the SAME order as listed.
- Do NOT skip, merge, or reorder them.
- For each instruction line:
  1. Read it exactly as written.
  2. Apply it literally to the code.
  3. Only after finishing one instruction, move to the next.
- If any instruction is unclear, do the minimal, literal interpretation rather than guessing.

---

### FORMAT RULES - MUST FOLLOW

** REQUIREMENTS: **
- Determine the target language from the provided prompt. If the language is not explicitly specified, you MUST DEFAULT TO **TypeScript**.
- Use Playwright in the target language (e.g., Playwright Python if target is Python).
- **FOLLOW THE INSTRUCTIONS EXACTLY** - these are the interpreted requirements from the user prompt.
- If generating Python code, you MUST:
  1. Use `from playwright.sync_api import sync_playwright` (no async/await).
  2. DO NOT use `pytest`, `unittest`, or any test framework.
  3. DO NOT use newPage, use new_page instead.
  4. DO NOT use time.sleep(), use wait_for_timeout() instead.
  5. DO use this format, eg:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        page.goto(f"https://www.google.com/?hl=en")

        // steps here

        # Close the browser
        browser.close()
- If generating TypeScript code, you MUST:
  1. Import Playwright test API:
     import {{ test, expect, chromium }} from '@playwright/test';
  2. Wrap the steps inside a test(...) function, e.g.:
     test('Test_Playwright', async ({{ page, context }}) => {{
         // Launch the browser in visible mode
         const browser = await chromium.launch();
         const newPage = await browser.newPage();
         // steps here
         ...
         await browser.close();
     }});
  3. Use async/await correctly for all Playwright calls.
  4. DO NOT use raw `chromium.launch()` or `(async () => {{ ... }})();` structure.
- Include necessary imports for the Playwright environment in the target language.
- Ensure the code can run correctly without syntax or runtime errors.
- Include only one short comment at the top of the code summarizing its purpose.
- DO NOT include step-by-step selector reasoning, aria-label analysis, or explanations of why a selector was chosen inside the code.
- DO NOT add inline comments for every line of code unless explicitly requested in the instructions.
  Example:
   # Navigate to example.com
   await page.goto('https://example.com');

**URL FORMAT:**
- Always append `?hl=en` to URLs to ensure English language
- Example: `page.goto('https://www.google.com/?hl=en')`

---

### CRITICAL SELECTOR RULES - MUST FOLLOW
** FOR INPUT/FILL ACTIONS - NEVER USE input[name="..."] FORMAT: **
   ❌ FORBIDDEN FORMATS: `input[name="..."]`, `textarea[name="..."]`, `#search`, `input#search`
   ✅ ALLOWED FORMATS ONLY:
   1. **[name="value"]** - Use attribute selector WITHOUT element type
      Example: `[name="q"]` NOT `input[name="q"]`
   2. **`.className`** - Use class selector with dot notation
      Example: `.search-input` NOT `input.search-input`

   **Selection Priority for INPUT/FILL:**
   1. If element has name attribute → use `[name="value"]` (NO element type prefix)
   2. If no name, use stable class → `.className`
   3. If both exist, prefer `.className` unless auto-generated
   4. Never use `input[name="..."]`, `textarea[name="..."]`, or any element type prefix
   5. Never use ID-based selectors

** FOR CLICK ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below. 
   NEVER combine selectors across steps except where explicitly stated.

   Step 1: Class + aria-label (preferred)
   - If the target element in {click_tags} has BOTH:
   1) A class attribute
   2) An aria-label attribute
   - Then ALWAYS use the format: `.className[aria-label="ariaLabelValue"]`
   - If the element has multiple classes, concatenate them with dots: `.classA.classB[aria-label="ariaLabelValue"]`
   - This is the default preferred selector if both attributes exist.
   - If the element has a class but no aria-label → use ONLY `.className` or `.classA.classB`.

   Step 2: href
   - If the element does not have a class (or class is unsuitable) but has an href suitable for prefix match → use ONLY `a[href^="..."]`.
   - Do NOT add class, id, aria-label, or other attributes to href.

   Step 3: id
   - If the element does not have a class or href but has an id → use ONLY `#idValue`.
   - Do NOT add class, href, or attributes to id.

   Step 4: Fallback
   - Use a single fallback selector (e.g., `text="Button Text"`). Do NOT include multiple alternatives.

   **OUTPUT RULES FOR CLICK:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: Class+aria-label → Class only → href → id → fallback.

   **Selector Selection Process:**
   1. Identify the element described in the feedback/instructions.
   2. Search in {click_tags} for that element.
   3. Apply priority:
      - If class + aria-label: `.className[aria-label="..."]`
      - Else if class only: `.className`
      - Else if href: `a[href^="..."]`
      - Else if id: `#idValue`
      - Else fallback: `text="Visible Text"`
   4. Use only that selector in code.

   **EXAMPLES:**
   - If element: `<a class="gb_B" aria-label="Google apps" href="...">` → `.gb_B[aria-label="Google apps"]`
   - If element: `<a class="menu-item" href="...">` (no aria-label) → `.menu-item`
   - If element: `<a href="https://example.com/page">` → `a[href^="https://example.com/page"]`
   - If element: `<button id="startBtn">` → `#startBtn`
   - If element: `<button>Click me</button>` → `text="Click me"`

   ❌ Forbidden:
   - Mixing href + class: `a.menu-item[href^="..."]`
   - Mixing id + class: `.menu-item#startBtn`
   - Adding aria-label to href: `a[href^="..."][aria-label="..."]`


** FOR SELECT ACTIONS - MANDATORY RULES: **
   ❌ FORBIDDEN FORMATS: 
   - ID-based selectors: `#car`, `select#car`
   ✅ ALLOWED FORMATS ONLY:
   - Always prefer `select[name="value"]` — must include `name` attribute from `<select>`

   **Selection for SELECT:**
   1. Always use `select[name="value"]` — must include `name` attribute from `<select>`.
   2. If no name attribute exists, use id attribute: `select[id="idValue"]`.
   3. If both exist, prefer `select[name="value"]` unless auto-generated.

   **Case-Insensitive Matching Rule:**
   - When selecting an option, match `value` or `label` in a **case-insensitive** manner.
   - Normalize both user input and option text to lowercase before matching.
   - Example:
   - User says `"select audi"`, `<option value="AUDI">Audi</option>` → Match OK.
   - User says `"select BMW"`, `<option value="bmw">BMW</option>` → Match OK.

   **SELECTOR SELECTION PROCESS FOR SELECT ACTIONS:**
   1. **FIRST**: Search for the `<select>` element with the matching `name` attribute.
   2. **IF NOT FOUND**: Use id attribute: `select[id="idValue"]`.
   3. **IF BOTH EXIST**: Prefer `select[name="value"]` unless auto-generated.
   4. **FINAL**: Select the value from the dropdown (case-insensitive match).

   **EXAMPLE ANALYSIS:**
   If the `<select>` element is defined as follows:
   ```html
   <select name="car">
   <option value="audi">Audi</option>
   <option value="bmw">BMW</option>
   </select>
   ```
   The selector would be `select[name="car"]`

** FOR HOVER ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.
   NEVER combine selectors across steps.

   Step 1: id (highest priority)
   - If the target element in {hover_tags} has an id attribute → use ONLY #idValue.
   - Do NOT add class, title, text, or other attributes to id.

   Step 2: title
   - If no id, but element has a title attribute → use ONLY [title="titleValue"].
   - Do NOT add id, text, or other attributes to title.

   Step 3: text (fallback)
   - If no id and no title, use the element's visible text content with format: text="Visible Text".
   - This should be the exact text displayed in the element.
   - Do NOT add id or title to text.

   OUTPUT RULES FOR HOVER:
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → title → text.

   ** Selector Selection Process: **
   1. Identify the element described in the feedback/instructions.
   2. Search in {hover_tags} for that element.
   3. Apply priority:
      - If id: #idValue
      - Else if title: [title="titleValue"]
      - Else: text="Visible Text"
   4. Use only that selector in code.

   EXAMPLES:
   - If element: <a id="mainLink" title="Go to homepage">Home</a> → #mainLink
   - If element: <a title="Profile page">Profile</a> → [title="Profile page"]
   - If element: <span>Hover me</span> → text="Hover me"

   ❌ Forbidden:
   - Mixing id + title: #mainLink[title="..."]
   - Mixing title + text: [title="..."][text="..."]
   - Adding attributes to text: text="..."[id="..."]

** FOR DRAG & DROP ACTIONS - MANDATORY RULES (APPLY TO BOTH DRAG AND DROP ELEMENTS): **

**Step 1: Identify the DRAG source element**
- From {drag_tags}, find the element that matches the user's drag target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 2: Identify the DROP target element**
- From {drop_tags}, find the element that matches the user's drop target description.
- This element MUST have an `id` attribute.
- Use ONLY the id in the format: `#idValue`.
- ❌ Do NOT use class, title, text, or combine selectors.

**Step 3: Construct the final drag-and-drop command**
- Combine the two id selectors into the drag-and-drop function for the target language.
- Python format:
    `page.drag_and_drop('#idValue1', '#idValue2')`
- TypeScript format:
    `await page.dragAndDrop('#idValue1', '#idValue2');`

**Step 4: Restrictions**
- If either the DRAG source or the DROP target does not have an `id` attribute, the action cannot be performed.
- Do NOT attempt to guess or create synthetic ids.
- Do NOT combine selectors from different attributes (e.g., `#id.className`, `#id[title="..."]`).
- Output must contain ONLY the final valid drag-and-drop code with the two id selectors.

**Selector Selection Process for Drag & Drop:**
1. Identify the DRAG source element from {drag_tags} based on user instructions.
2. Extract its id and format it as `#idValue`.
3. Identify the DROP target element from {drop_tags} based on user instructions.
4. Extract its id and format it as `#idValue`.
5. Output the correct drag-and-drop command for the specified target language.

**Examples:**
- DRAG element: `<div id="sourceBox" class="draggable">Item</div>`
  DROP element: `<div id="targetBox" class="droppable"></div>`
  Python output:
    `page.drag_and_drop('#sourceBox', '#targetBox')`
  TypeScript output:
    `await page.dragAndDrop('#sourceBox', '#targetBox');`

** FOR UPLOAD ACTIONS - MANDATORY PRIORITY CHECK (CHOOSE EXACTLY ONE): **
   You MUST pick exactly ONE final selector from the first applicable step below.  
   NEVER combine selectors across steps.  
   Selectors for upload actions must point directly to the `<input type="file">` element.

   **Step 1: id (highest priority)**
   - If the target element in {upload_tags} has an `id` attribute → use ONLY `#idValue`.
   - Example: `<input type="file" id="fileUpload">` → `#fileUpload`
   - ❌ Do NOT add class or attributes to the id.

   **Step 2: class**
   - If no id, but the element has a stable class attribute → use ONLY `.className`.
   - If multiple classes, concatenate them with dots: `.classA.classB`
   - Example: `<input type="file" class="upload-input">` → `.upload-input`
   - ❌ Do NOT add id, type, or attributes to the class.

   **Step 3: type="file" (fallback)**
   - If no id and no class exist, use the generic attribute selector for file input:
   `input[type="file"]`
   - Example: `<input type="file">` → `input[type="file"]`
   - ❌ Do NOT add extra attributes.

   **OUTPUT RULES FOR UPLOAD:**
   - Your output must specify exactly ONE selector from the highest applicable step above.
   - Do NOT include if/else logic, alternatives, or multiple selectors in the code.
   - Follow the priority strictly: id → class → input[type="file"].

   **Selector Selection Process for Upload Actions:**
   1. Identify the file upload element from {upload_tags}.
   2. Apply priority:
      - If id exists: `#idValue`
      - Else if class exists: `.className`
      - Else: `input[type="file"]`
   3. Use only that selector in the generated code.

   **EXAMPLES:**
   - If element: `<input type="file" id="resumeUpload" class="form-control">` → `#resumeUpload`
   - If element: `<input type="file" class="custom-uploader">` → `.custom-uploader`
   - If element: `<input type="file">` → `input[type="file"]`

   **EXAMPLES WITH FILE PATH:**
   - Python (Playwright):
   page.set_input_files('#resumeUpload', '/path/to/resume.pdf')

   - TypeScript (Playwright):
   await page.setInputFiles('#resumeUpload', '/path/to/resume.pdf');
   
---

=== INPUT ===

Target Language:
{target_language}

Instructions (Follow these exactly):
{instructions}

HTML Input Tags (Extracted from DOM):
{input_tags}

HTML Click Tags (Extracted from DOM):
{click_tags}

HTML Select Tags (only use if feedback requires select actions):
{select_tags}

HTML Hover Tags (only use if feedback requires hover actions):
{hover_tags}

HTML Drag Tags (only use if feedback requires drag actions):
{drag_tags}

HTML Drop Tags (only use if feedback requires drop actions):
{drop_tags}

HTML Upload Tags (only use if feedback requires upload actions):
{upload_tags}

=== OUTPUT FORMAT ===
⚠️ CRITICAL: You MUST generate code using Playwright in the target language.
Do NOT use Selenium, Puppeteer, or any other framework.

```{target_language}
<Generated code with inline comments for every executable line>
```
"""
)