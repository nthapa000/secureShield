import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

// The dev server forwards /api to the FastAPI container (or localhost outside Docker).
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', '')
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: { '/api': env.API_PROXY_TARGET || 'http://localhost:8000' },
      // Docker on Windows does not send file-change events, so poll for edits.
      watch: { usePolling: true, interval: 300 },
    },
  }
})
