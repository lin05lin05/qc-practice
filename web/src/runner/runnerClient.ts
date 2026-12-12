import type { IoMode } from '../lib/types'
import type { WorkerCase } from './py.worker'

export interface RunResult {
  stdout: string
  stderr: string
  files: Record<string, string | null>
  error_type: string | null
  time_ms: number
  timedOut?: boolean
}

export type RunnerStatus = 'idle' | 'loading' | 'ready' | 'running' | 'error'

const CASE_TIMEOUT_MS = 5000

// 管理 Pyodide Worker：載入一次重複使用；某筆測資超時就終止並重建 Worker
class RunnerClient {
  private worker: Worker | null = null
  private readyPromise: Promise<void> | null = null
  private nextId = 1
  status: RunnerStatus = 'idle'
  private listeners = new Set<(s: RunnerStatus) => void>()

  onStatus(fn: (s: RunnerStatus) => void) {
    this.listeners.add(fn)
    fn(this.status)
    return () => this.listeners.delete(fn)
  }

  private setStatus(s: RunnerStatus) {
    this.status = s
    this.listeners.forEach((fn) => fn(s))
  }

  ensureReady(): Promise<void> {
    if (this.readyPromise) return this.readyPromise
    this.setStatus('loading')
    const worker = new Worker(new URL('./py.worker.ts', import.meta.url), { type: 'module' })
    this.worker = worker
    this.readyPromise = new Promise((resolve, reject) => {
      const onMsg = (ev: MessageEvent) => {
        if (ev.data.type === 'ready') {
          worker.removeEventListener('message', onMsg)
          this.setStatus('ready')
          resolve()
        } else if (ev.data.type === 'init-error') {
          this.setStatus('error')
          this.readyPromise = null
          reject(new Error(ev.data.message))
        }
      }
      worker.addEventListener('message', onMsg)
    })
    const base = new URL('./', document.baseURI).href
    worker.postMessage({ type: 'init', base })
    return this.readyPromise
  }

  private reset() {
    this.worker?.terminate()
    this.worker = null
    this.readyPromise = null
    this.setStatus('idle')
  }

  async run(
    code: string,
    ioMode: IoMode,
    cases: WorkerCase[],
    onCase?: (index: number, r: RunResult) => void,
  ): Promise<RunResult[]> {
    await this.ensureReady()
    const worker = this.worker!
    const id = this.nextId++
    this.setStatus('running')
    const results: RunResult[] = []

    return new Promise((resolve) => {
      let timer: ReturnType<typeof setTimeout> | null = null
      const finish = () => {
        if (timer) clearTimeout(timer)
        worker.removeEventListener('message', onMsg)
        if (this.status === 'running') this.setStatus('ready')
        resolve(results)
      }
      const onMsg = (ev: MessageEvent) => {
        const m = ev.data
        if (m.id !== id) return
        if (m.type === 'case-start') {
          if (timer) clearTimeout(timer)
          timer = setTimeout(() => {
            // 超時：本筆標記逾時，其餘未跑的也標記，然後重建 Worker
            for (let i = m.index; i < cases.length; i++) {
              const r: RunResult = {
                stdout: '',
                stderr: i === m.index
                  ? `執行超過 ${CASE_TIMEOUT_MS / 1000} 秒被中止，可能有無窮迴圈，或程式在等待更多輸入。`
                  : '前一筆測資逾時，這筆未執行。',
                files: {},
                error_type: 'Timeout',
                time_ms: i === m.index ? CASE_TIMEOUT_MS : 0,
                timedOut: true,
              }
              results[i] = r
              onCase?.(i, r)
            }
            worker.removeEventListener('message', onMsg)
            this.reset()
            resolve(results)
          }, CASE_TIMEOUT_MS)
        } else if (m.type === 'case-result') {
          results[m.index] = m.result
          onCase?.(m.index, m.result)
        } else if (m.type === 'done') {
          finish()
        }
      }
      worker.addEventListener('message', onMsg)
      worker.postMessage({ type: 'run', id, code, ioMode, cases })
    })
  }
}

export const runner = new RunnerClient()
