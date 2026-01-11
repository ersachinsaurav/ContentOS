import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import { readFileSync } from 'fs'
import { resolve, dirname } from 'path'
import { fileURLToPath } from 'url'

const __dirname = dirname(fileURLToPath(import.meta.url))

// Load ports from root .env file
function loadPorts() {
  try {
    const envPath = resolve(__dirname, '..', '.env')
    const envContent = readFileSync(envPath, 'utf-8')
    const ports = {}
    envContent.split('\n').forEach(line => {
      const match = line.match(/^PORT_(\w+)=(\d+)/)
      if (match) {
        ports[match[1].toLowerCase()] = parseInt(match[2])
      }
    })
    return {
      backend: ports.backend || 5221,
      frontend: ports.frontend || 5224,
    }
  } catch (e) {
    return { backend: 5221, frontend: 5224 }
  }
}

const ports = loadPorts()

export default defineConfig({
  plugins: [react()],
  server: {
    port: ports.frontend,
    proxy: {
      '/api': {
        target: `http://localhost:${ports.backend}`,
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, '')
      }
    }
  }
})
