import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.js.org/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/incident': 'http://localhost:8000',
      '/units': 'http://localhost:8000',
      '/coverage': 'http://localhost:8000',
      '/override': 'http://localhost:8000',
    }
  }
})
