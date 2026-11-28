import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), 'PYROGATE_')
  const target = process.env.PYROGATE_API_TARGET || env.PYROGATE_API_TARGET || 'http://127.0.0.1:8000'
  const proxy = Object.fromEntries(['/api', '/livez', '/healthz', '/docs', '/openapi.json'].map(path =>
    [path, { target, changeOrigin: true }]))
  return {
    plugins: [react()],
    server: { host: '127.0.0.1', strictPort: true, proxy },
    preview: { host: '127.0.0.1', strictPort: true, proxy },
  }
})
