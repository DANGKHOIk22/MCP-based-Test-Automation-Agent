const { contextBridge, ipcRenderer } = require("electron");

window.addEventListener("DOMContentLoaded", () => {
  const replaceText = (selector, text) => {
    const element = document.getElementById(selector);
    if (element) {
      element.innerText = text;
    }
  };
  for (const type of ["chrome", "node", "electron"]) {
    replaceText(`${type}-version`, process.versions[type] || "");
  }
});

contextBridge.exposeInMainWorld("electronAPI", {
  isElectron: true,
  runToolViaMCP: (toolName, args, toolStatus, config) => ipcRenderer.invoke("run-tool-via-mcp", toolName, args, toolStatus, config),
  getToolMapServer: () => ipcRenderer.invoke("get-tool-map-server"),
  openMCPConfigFolder: () => ipcRenderer.invoke('open-mcp-config-folder'),
});

