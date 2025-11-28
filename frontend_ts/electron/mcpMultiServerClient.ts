import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import * as fs from 'fs';
import * as path from 'path';

type MCPServerConfig = {
  command: string;
  args?: string[];
  env?: Record<string, string>;
};

type MCPConfig = {
  mcpServers: {
    [key: string]: MCPServerConfig;
  };
};

class MCPMultiServerClient {
  private clients: Map<string, Client> = new Map();
  private transports: Map<string, StdioClientTransport> = new Map();

  async connectAll(): Promise<string[]> {
    const PROJECT_ROOT_PATH = path.resolve(__dirname, "..");
    const configPath = path.resolve(PROJECT_ROOT_PATH, 'release/win-unpacked/resources/mcp_config.json')
    const configContent = fs.readFileSync(configPath, 'utf-8');
    const config: MCPConfig = JSON.parse(configContent);
  
    const servers = config.mcpServers || {};
    const connectedServers: string[] = [];
  
    for (const [serverName, serverConfig] of Object.entries(servers)) {
      try {
        console.log(`Starting MCP server: ${serverName}...`);
  
        const transport = new StdioClientTransport({
          command: serverConfig.command,
          args: serverConfig.args || [],
          env: {
            ...process.env,
            NODE_ENV: 'production',
            ...(serverConfig.env || {}),
          },
          stderr: 'pipe',
        });
  
        const client = new Client(
          {
            name: `electron-mcp-client-${serverName}`,
            version: '1.0.0',
          },
          {
            capabilities: {
              roots: { listChanged: false },
            },
          }
        );
  
        await client.connect(transport);
  
        this.clients.set(serverName, client);
        this.transports.set(serverName, transport);
        connectedServers.push(serverName);
  
        console.log(`MCP server '${serverName}' connected.`);
      } catch (err) {
        console.error(`Failed to connect MCP server '${serverName}':`, err);
      }
    }
  
    return connectedServers;
  }
  
  async listTools(serverName: string) {
    const client = this.clients.get(serverName);
    if (!client) throw new Error(`Client for server '${serverName}' not found`);
    return await client.listTools();
  }

  async callTool(serverName: string, tool: string, args: any = {}, config: any = {}) {
    const client = this.clients.get(serverName);
    if (!client) throw new Error(`Client for server '${serverName}' not found`);

    const params: { name: string; arguments?: Record<string, unknown> } = { name: tool };
    if (args && typeof args === 'object' && !Array.isArray(args)) {
      params.arguments = args;
    }

    return await client.callTool(params, undefined, config);
  }

  async disconnectAll() {
    for (const [name, client] of this.clients) {
      await client.close();
    }
    for (const [name, transport] of this.transports) {
      await transport.close();
    }

    this.clients.clear();
    this.transports.clear();
    console.log('🔌 All MCP clients disconnected.');
  }

  getConnectedServers(): string[] {
    return Array.from(this.clients.keys());
  }

  isReady(serverName: string): boolean {
    return this.clients.has(serverName);
  }
}

export default MCPMultiServerClient;
