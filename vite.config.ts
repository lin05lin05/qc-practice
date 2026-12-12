import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// base: './' 讓網站放在 GitHub Pages 任何子路徑都能運作（搭配 HashRouter）
export default defineConfig({
  plugins: [react()],
  base: './',
  worker: { format: 'es' },
})
