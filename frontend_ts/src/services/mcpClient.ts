// electron/runToolViaMCP.ts
import { spawn } from 'child_process';
import * as readline from 'readline';

type MCPMessage = {
  type: string;
  id?: string;
  tool?: string;
  input?: any;
  output?: any;
};

export async function runToolViaMCP(toolName: string, args: any): Promise<{ output?: any }> {
  console.log('runToolViaMCP', toolName, args);
  return new Promise((resolve, reject) => {
    const isWindows = process.platform === 'win32';

    // ✅ Chạy MCP server qua npx
    const child = spawn('npx', ['-y', '@executeautomation/playwright-mcp-server'], {
      stdio: ['pipe', 'pipe', 'pipe'],
      shell: isWindows,
      detached: false,
    });

    const rl = readline.createInterface({
      input: child.stdout!,
    });

    rl.on('line', (line) => {
      try {
        const trimmed = line.trim();
        if (!trimmed.startsWith('{')) {
          console.log('[STDOUT]', trimmed); // log các dòng không phải JSON để debug
          return;
        }

        const res: MCPMessage = JSON.parse(trimmed);
        console.log('[MCP]', res);

        if (res.type === 'session_initialized') {
          const toolCall = {
            type: 'tool_call',
            id: 'tool-1',
            tool: toolName,
            input: args,
          };
          child.stdin?.write(JSON.stringify(toolCall) + '\n');
        }

        if (res.type === 'tool_response') {
          rl.close();
          child.kill();
          resolve({ output: res.output });
        }
      } catch (err) {
        console.error('❌ Invalid JSON from MCP:', line);
        rl.close();
        child.kill();
        reject(new Error(`Invalid JSON: ${line}`));
      }
    });

    child.stderr?.on('data', (data) => {
      console.error('[MCP STDERR]', data.toString());
    });

    child.on('error', (err) => {
      console.error('❌ MCP spawn error:', err);
      reject(err);
    });

    // Gửi lệnh initialize
    const initMessage = {
      type: 'initialize',
      id: 'init-1',
    };
    child.stdin?.write(JSON.stringify(initMessage) + '\n');
  });
}
