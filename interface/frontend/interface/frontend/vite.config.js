import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.js.org/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const backendUrl = env.VITE_API_URL || 'http://localhost:8000'

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/incident': backendUrl,
        '/units':    backendUrl,
        '/coverage': backendUrl,
        '/override': backendUrl,
        '/ws': {
          target: backendUrl.replace(/^http/, 'ws'),
          ws: true,
        }
      }
    }
  }
})
