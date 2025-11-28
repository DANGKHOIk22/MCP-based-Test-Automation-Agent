// mcpClient.ts - MCP Client wrapper for Playwright via modelcontextprotocol/sdk

import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import * as fs from 'fs';
import * as path from 'path';

type MCPConfig = {
  mcpServers: {
    [key: string]: {
      command: string;
      args?: string[];
      env?: Record<string, string>;
    };
  };
};

class MCPPlaywrightClient {
  private client: Client | null = null;
  private transport: StdioClientTransport | null = null;
  // private process: ChildProcess | null = null;
  private isConnected = false;

  // async connect() {
  //   try {
  //     console.log('Starting MCP Playwright server...');
    
  //     // Use StdioClientTransport to spawn the process
  //     this.transport = new StdioClientTransport({
  //       command: "npx",
  //       args: ['-y', '@executeautomation/playwright-mcp-server'],
  //       env: {
  //         ...process.env,
  //         NODE_ENV: 'production'
  //       },
  //       stderr: 'pipe'
  //     });

  //     this.client = new Client({
  //       name: 'electron-mcp-client',
  //       version: '1.0.0'
  //     }, {
  //       capabilities: {
  //         roots: { listChanged: false }
  //       }
  //     });

  //     await this.client.connect(this.transport);
  //     this.isConnected = true;
  //     console.log('MCP Client connected successfully');
  //   } catch (error) {
  //     console.error('Failed to connect to MCP server:', error);
  //     throw error;
  //   }
  // }

  async connect(serverName: string = 'playwright') {
    try {
      const PROJECT_ROOT_PATH = path.resolve(__dirname, "..");
      const configPath = path.join(PROJECT_ROOT_PATH, 'electron', 'mcp_config.json')
      const configContent = fs.readFileSync(configPath, 'utf-8');
      const config: MCPConfig = JSON.parse(configContent);

      const serverConfig = config.mcpServers?.[serverName];
      if (!serverConfig) {
        throw new Error(`MCP server config for '${serverName}' not found in mcp_config.json`);
      }

      console.log(`Starting MCP server: ${serverName}...`);

      this.transport = new StdioClientTransport({
        command: serverConfig.command,
        args: serverConfig.args || [],
        env: {
          ...process.env,
          NODE_ENV: 'production',
          ...(serverConfig.env || {})
        },
        stderr: 'pipe'
      });

      this.client = new Client(
        {
          name: `electron-mcp-client-${serverName}`,
          version: '1.0.0'
        },
        {
          capabilities: {
            roots: { listChanged: false }
          }
        }
      );

      await this.client.connect(this.transport);
      this.isConnected = true;
      console.log(`MCP Client (${serverName}) connected successfully`);
    } catch (error) {
      console.error('Failed to connect to MCP server:', error);
      throw error;
    }
  }

  async listTools() {
    if (!this.client || !this.isConnected) {
      throw new Error('Not connected to MCP server');
    }

    try {
      const response = await this.client.listTools();
      return response;
    } catch (error) {
      console.error('Failed to list tools:', error);
      throw error;
    }
  }

  async callTool(name: string, args: any = {}) {
    if (!this.client || !this.isConnected) {
      throw new Error('Not connected to MCP server');
    }
    const params: { name: string; arguments?: Record<string, unknown> } = { name };
    if (args && typeof args === 'object' && !Array.isArray(args)) {
      params.arguments = args;
    }
    try {
      const response = await this.client.callTool(
        params
      );
      return response;
    } catch (error) {
      console.error(`Failed to call tool ${name}:`, error);
      throw error;
    }
  }

  async disconnect() {
    try {
      if (this.client) {
        await this.client.close();
        this.client = null;
      }

      if (this.transport) {
        await this.transport.close();
        this.transport = null;
      }

      this.isConnected = false;
      console.log('MCP Client disconnected');
    } catch (error) {
      console.error('Error during disconnect:', error);
    }
  }

  isReady(): boolean {
    return this.isConnected && this.client !== null;
  }
}

export default MCPPlaywrightClient;
