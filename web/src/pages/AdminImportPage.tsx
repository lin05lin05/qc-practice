import { useState } from 'react'
import { supabase } from '../lib/supabase'
import type { BankFile } from '../lib/types'

// 網站內建的題庫檔（public/bank/），之後每轉錄完一批就加進來
const BUILTIN = [
  { file: 'units_1_3.json', label: '第 1～3 類（30 題）' },
  { file: 'units_4_6.json', label: '第 4～6 類（30 題）' },
  { file: 'units_7_9.json', label: '第 7～9 類（30 題）' },
]

interface Preview {
  data: BankFile
  newUnits: string[]
  newQuestions: string[]
  updatedQuestions: string[]
  caseCount: number
  hiddenCount: number
}

function validate(d: unknown): string | null {
  const b = d as BankFile
  if (!b || !Array.isArray(b.units) || !Array.isArray(b.questions)) return '格式錯誤：需要 units 與 questions 兩個陣列'
  const unitCodes = new Set(b.units.map((u) => u.code))
  for (const q of b.questions) {
    if (!q.code || !q.title || !q.description_md) return `題目缺少 code / title / description_md：${q.code ?? '(無代碼)'}`
    if (!unitCodes.has(q.unit_code)) return `題目 ${q.code} 的單元 ${q.unit_code} 不在檔案的 units 裡`
    if (!q.test_cases?.some((t) => t.is_sample)) return `題目 ${q.code} 沒有任何範例測資`
  }
  return null
}

export default function AdminImportPage() {
  const [preview, setPreview] = useState<Preview | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const prepare = async (text: string) => {
    setError(null)
    setResult(null)
    setPreview(null)
    let data: BankFile
    try {
      data = JSON.parse(text)
    } catch {
      return setError('不是有效的 JSON 檔案')
    }
    const problem = validate(data)
    if (problem) return setError(problem)
    const [u, q] = await Promise.all([
      supabase.from('units').select('code'),
      supabase.from('questions').select('code'),
    ])
    const existingUnits = new Set((u.data ?? []).map((r) => r.code))
    const existingQs = new Set((q.data ?? []).map((r) => r.code))
    const cases = data.questions.flatMap((x) => x.test_cases ?? [])
    setPreview({
      data,
      newUnits: data.units.filter((x) => !existingUnits.has(x.code)).map((x) => `${x.code} ${x.title}`),
      newQuestions: data.questions.filter((x) => !existingQs.has(x.code)).map((x) => x.code),
      updatedQuestions: data.questions.filter((x) => existingQs.has(x.code)).map((x) => x.code),
      caseCount: cases.length,
      hiddenCount: cases.filter((c) => !c.is_sample).length,
    })
  }

  const loadBuiltin = async (file: string) => {
    const res = await fetch(`./bank/${file}`)
    if (!res.ok) return setError(`讀取內建題庫失敗（${res.status}）`)
    prepare(await res.text())
  }

  const doImport = async () => {
    if (!preview) return
    setBusy(true)
    const { data, error } = await supabase.rpc('import_bank', { payload: preview.data })
    setBusy(false)
    if (error) return setError(`匯入失敗：${error.message}`)
    setResult(`匯入完成：${data.units} 個單元、${data.questions} 題、${data.test_cases} 筆測資。`)
    setPreview(null)
  }

  return (
    <div className="page narrow">
      <h2>📦 匯入題庫</h2>
      <p className="muted">
        以題目代碼（例如 PY101）比對：已存在的題目會更新內容，該題的測資會整批換新；不存在的會新增。學生的提交紀錄不受影響。
      </p>

      <div className="card">
        <h3>內建題庫</h3>
        {BUILTIN.map((b) => (
          <button key={b.file} className="btn" onClick={() => loadBuiltin(b.file)}>
            載入 {b.label}
          </button>
        ))}
        <h3>或上傳 JSON 檔</h3>
        <input
          type="file"
          accept="application/json,.json"
          onChange={async (e) => {
            const f = e.target.files?.[0]
            if (f) prepare(await f.text())
            e.target.value = ''
          }}
        />
      </div>

      {error && <p className="error">{error}</p>}
      {result && <p className="success">{result}</p>}

      {preview && (
        <div className="card">
          <h3>匯入前預覽</h3>
          <ul className="preview-list">
            <li>單元：{preview.data.units.length} 個（新增 {preview.newUnits.length}）</li>
            <li>新增題目：{preview.newQuestions.length} 題 {preview.newQuestions.length > 0 && <span className="muted">（{preview.newQuestions.join('、')}）</span>}</li>
            <li>更新題目：{preview.updatedQuestions.length} 題 {preview.updatedQuestions.length > 0 && <span className="muted">（{preview.updatedQuestions.join('、')}）</span>}</li>
            <li>測資：共 {preview.caseCount} 筆，其中隱藏測資 {preview.hiddenCount} 筆</li>
          </ul>
          <button className="btn primary" onClick={doImport} disabled={busy}>
            {busy ? '匯入中…' : '確認匯入'}
          </button>
        </div>
      )}
    </div>
  )
}
