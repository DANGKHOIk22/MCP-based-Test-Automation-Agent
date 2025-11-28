import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import electron from 'vite-plugin-electron'
import renderer from 'vite-plugin-electron-renderer'
import fs from 'fs'
import path from 'path'

import { fileURLToPath } from "node:url";
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PROJECT_ROOT_PATH = path.resolve(__dirname, "..");

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    react(),
    electron([
      {
        entry: 'electron/main.ts',
        vite: {
          build: {
            outDir: 'dist-electron',
            emptyOutDir: false,
            rollupOptions: {
              external: ['modelcontextprotocol/sdk'],
            },
          },
        },
      },
      {
        entry: 'electron/preload.ts',
        // onstart: 'continue',
        vite: {
          build: {
            outDir: 'dist-electron',
            emptyOutDir: false,
          },
        },
      },
    ]),
    renderer(),
    {
      name: 'copy-mcp-config',
      closeBundle() {
        const src = path.resolve(PROJECT_ROOT_PATH, 'electron/mcp_config.json')
        const dest = path.resolve(PROJECT_ROOT_PATH, 'release/win-unpacked/resources/mcp_config.json');
        try {
          fs.copyFileSync(src, dest)
        } catch (err) {
          console.error(`Error copy mcp_config.json:`, err)
        }
      },
    },
  ],
})
