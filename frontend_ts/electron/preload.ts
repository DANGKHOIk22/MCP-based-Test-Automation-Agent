import { contextBridge, ipcRenderer } from 'electron';

window.addEventListener('DOMContentLoaded', () => {
  const replaceText = (selector: string, text: string) => {
    const element = document.getElementById(selector);
    if (element) {
      element.innerText = text;
    }
  };

  for (const type of ['chrome', 'node', 'electron']) {
    // ép kiểu để tránh lỗi TypeScript
    const version = process.versions[type as keyof NodeJS.ProcessVersions] || '';
    replaceText(`${type}-version`, version);
  }
});

contextBridge.exposeInMainWorld('electronAPI', {
  isElectron: true,
  runToolViaMCP: (
    toolName: string,
    args: unknown,
    toolStatus?: unknown,
    config?: unknown
  ) => ipcRenderer.invoke('run-tool-via-mcp', toolName, args, toolStatus, config),

  getToolMapServer: () => ipcRenderer.invoke('get-tool-map-server'),

  openMCPConfigFolder: () => ipcRenderer.invoke('open-mcp-config-folder')
});
