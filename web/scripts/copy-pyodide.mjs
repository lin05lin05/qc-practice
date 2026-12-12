// 把 Pyodide 執行檔複製到 public/pyodide，讓網站自己提供（不依賴外部 CDN）
import { cpSync, mkdirSync } from 'node:fs'
const files = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
mkdirSync('public/pyodide', { recursive: true })
for (const f of files) cpSync(`node_modules/pyodide/${f}`, `public/pyodide/${f}`)
console.log('Pyodide files copied to public/pyodide')
