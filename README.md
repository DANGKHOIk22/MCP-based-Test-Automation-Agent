# Project Setup Guide

## Prerequisites
- [Node.js](https://nodejs.org/) & npm
- [Python 3.13+](https://www.python.org/downloads/)
- `pip` (Python package installer)

## MCP Playwright
You can install the package using either npm, mcp-get, or Smithery:

1. Using npm:
    ```bash
    npm install -g @executeautomation/playwright-mcp-server
2. Using mcp-get:
    ```bash
    npx @michaellatman/mcp-get@latest install @executeautomation/playwright-mcp-server
3. Using Smithery
    ```bash
    npx @smithery/cli install @executeautomation/playwright-mcp-server --client claude
## Frontend
1. Download `node_modules.zip`, place the extracted `node_modules` folder inside `frontend_ts`, and unzip it.
2. Navigate to the frontend folder:
   ```bash
   cd frontend_ts
3. Build the project:
   ```bash
   npm run dist
4. Start the development server:
   ```bash
   npm run dev
## Backend
1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate   # On Linux/Mac
   .\venv\Scripts\activate      # On Windows
2. Install dependencies:
   ```bash
   pip install -r ./backend/requirements.txt
3. Run the backend server:
   ```bash
   python ./backend/app.py
4. (Optional) Deactivate the virtual environment when finished:
   ```bash
   deactivate
