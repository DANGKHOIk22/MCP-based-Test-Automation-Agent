import { app, BrowserWindow, ipcMain, shell } from "electron";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawn, ChildProcessWithoutNullStreams } from "child_process";
import * as fs from "fs";
import * as readline from "readline";
import MCPMultiServerClient from "./mcpMultiServerClient";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT_PATH = path.resolve(__dirname, "..");
const DIST_PATH = path.join(__dirname, "../dist");
const VITE_PUBLIC_PATH = app.isPackaged
  ? DIST_PATH
  : path.join(DIST_PATH, "../public");

process.env.DIST = DIST_PATH;
process.env.VITE_PUBLIC = VITE_PUBLIC_PATH;

let win: BrowserWindow | null = null;
let mcpProcess: ChildProcessWithoutNullStreams | null = null;
let mcpClient: MCPMultiServerClient | null = null;
let listServers: string[] = [];
let toolsMap: Record<string, any> = {};

// ====================== Electron Window ===========================
async function createWindow() {
  win = new BrowserWindow({
    icon: path.join(VITE_PUBLIC_PATH, "logo.svg"),
    width: 1280,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mcpClient = new MCPMultiServerClient();

  try {
    listServers = await mcpClient.connectAll();
    console.log("list server", listServers);
    console.log("MCP Client is ready");

    for (const serverName of listServers) {
      const toolList = await mcpClient.listTools(serverName);
      toolsMap[serverName] = toolList;
    }

    win.webContents.send("mcp-status", "connected");
  } catch (error) {
    console.error("Failed to connect MCP client:", error);
    win.webContents.send("mcp-status", "disconnected");
    win.webContents.send("mcp-error", error.message);
  }

  win.loadFile("index.html");

  win.webContents.on("did-fail-load", (_e, code, desc, url) => {
    console.error(`Failed to load: ${desc} (code ${code}) from ${url}`);
  });

  // ====================== IPC HANDLERS ===========================

  ipcMain.handle(
    "run-tool-via-mcp",
    async (_event, toolName: string, args: any, toolStatus: any, config: any = {}) => {
      if (!mcpClient) {
        return { success: false, error: "MCP client not initialized" };
      }

      const servers = Object.keys(toolStatus);

      for (const serverName of servers) {
        const isToolEnabled = toolStatus?.[serverName]?.[toolName] === true;
        const isClientReady = mcpClient.isReady(serverName);
        const serverToolList = toolsMap?.[serverName]?.tools || [];
        const toolExists = serverToolList.some((t: any) => t.name === toolName);

        if (isToolEnabled && isClientReady && toolExists) {
          try {
            const result = await mcpClient.callTool(serverName, toolName, args, config);
            return { success: true, result };
          } catch (error: any) {
            return {
              success: false,
              error:
                `Tool '${toolName}' failed on '${serverName}': ` +
                (error.message || String(error)),
            };
          }
        }
      }

      return {
        success: false,
        error: `No available server found with tool '${toolName}' enabled, existing and ready.`,
      };
    }
  );

  ipcMain.handle("get-tool-map-server", async () => {
    return toolsMap;
  });



  ipcMain.handle("open-mcp-config-folder", async () => {
    // const MCP_CONFIG_PATH = path.resolve(PROJECT_ROOT_PATH, 'release/win-unpacked/resources/mcp_config.json');
    // console.log("mcp config path", MCP_CONFIG_PATH);
    const MCP_CONFIG_PATH = app.isPackaged
      ? path.join(process.resourcesPath, 'mcp_config.json')
      : path.join(__dirname, '../electron/mcp_config.json');

    console.log('mcpConfigPath:', MCP_CONFIG_PATH);
    try {
      const folderPath = path.dirname(MCP_CONFIG_PATH);
      await shell.openPath(folderPath);
    } catch (err) {
      console.error("[IPC] Failed to open config folder:", err);
    }
  });

  win.webContents.on("did-finish-load", () => {
    win?.webContents.send("main-process-message", new Date().toLocaleString());
  });

  if (process.env.VITE_DEV_SERVER_URL) {
    win.loadURL(process.env.VITE_DEV_SERVER_URL);
  } else {
    win.loadFile(path.join(DIST_PATH, "index.html"));
  }
}

// ====================== App Lifecycle ===========================
app.whenReady().then(() => {
  createWindow();
});

app.on("window-all-closed", () => {
  if (mcpProcess) {
    mcpProcess.kill();
    mcpProcess = null;
  }

  if (process.platform !== "darwin") {
    app.quit();
  }
});

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    createWindow();
  }
});
