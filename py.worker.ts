/// <reference lib="webworker" />
// Pyodide 執行 Worker：在背景執行學生程式，主畫面不會卡住；無窮迴圈時主程式直接終止這個 Worker
import runnerSource from './runner.py?raw'

/* eslint-disable @typescript-eslint/no-explicit-any */
let pyodide: any = null

export interface WorkerCase {
  input: string
  filesBefore: Record<string, string> | null
  filesAfter: string[]
}

type InMsg =
  | { type: 'init'; base: string }
  | { type: 'run'; id: number; code: string; ioMode: string; cases: WorkerCase[] }

async function init(base: string) {
  const mod = await import(/* @vite-ignore */ `${base}pyodide/pyodide.mjs`)
  pyodide = await mod.loadPyodide({ indexURL: `${base}pyodide/` })
  pyodide.runPython(runnerSource)
}

self.onmessage = async (ev: MessageEvent<InMsg>) => {
  const msg = ev.data
  if (msg.type === 'init') {
    try {
      await init(msg.base)
      self.postMessage({ type: 'ready' })
    } catch (e) {
      self.postMessage({ type: 'init-error', message: String(e) })
    }
    return
  }
  if (msg.type === 'run') {
    const runUserCode = pyodide.globals.get('run_user_code')
    for (let i = 0; i < msg.cases.length; i++) {
      const c = msg.cases[i]
      self.postMessage({ type: 'case-start', id: msg.id, index: i })
      const t0 = performance.now()
      let result: any
      try {
        const py = runUserCode(
          msg.code,
          c.input,
          msg.ioMode,
          pyodide.toPy(c.filesBefore ?? {}),
          pyodide.toPy(c.filesAfter ?? []),
          '/tmp/tqc_run',
        )
        result = py.toJs({ dict_converter: Object.fromEntries })
        py.destroy()
      } catch (e) {
        result = { stdout: '', stderr: String(e), files: {}, error_type: 'InternalError' }
      }
      self.postMessage({
        type: 'case-result',
        id: msg.id,
        index: i,
        result: { ...result, time_ms: Math.round(performance.now() - t0) },
      })
    }
    runUserCode.destroy()
    self.postMessage({ type: 'done', id: msg.id })
  }
}
