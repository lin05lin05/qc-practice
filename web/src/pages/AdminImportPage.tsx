import { useState } from 'react'
import { supabase } from '../lib/supabase'
import type { BankFile } from '../lib/types'
import { validateItsBank, type ItsBankFile } from '../lib/its'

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
      <ItsImport />
      <h3 className="section-title">🔨 TQC 實戰題</h3>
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
        <HintsOnly />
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

// ITS 觀念選擇題匯入（以題號比對：已存在就更新題目、選項、答案與解析）
function ItsImport() {
  const [data, setData] = useState<ItsBankFile | null>(null)
  const [info, setInfo] = useState<{ newQ: number; upd: number } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const prepare = async (text: string) => {
    setError(null)
    setResult(null)
    setData(null)
    let d: ItsBankFile
    try {
      d = JSON.parse(text)
    } catch {
      return setError('不是有效的 JSON 檔案')
    }
    const problem = validateItsBank(d)
    if (problem) return setError(problem)
    const { data: ex } = await supabase.from('its_questions').select('code')
    const have = new Set((ex ?? []).map((r) => r.code))
    setInfo({ newQ: d.questions.filter((q) => !have.has(q.code)).length, upd: d.questions.filter((q) => have.has(q.code)).length })
    setData(d)
  }
  const loadBuiltin = async (file = 'its.json') => {
    const res = await fetch(`./bank/${file}`)
    if (!res.ok) return setError(`讀取內建題庫失敗（${res.status}）`)
    prepare(await res.text())
  }
  const doImport = async () => {
    if (!data) return
    setBusy(true)
    const { data: r, error } = await supabase.rpc('its_import', { payload: data })
    setBusy(false)
    if (error) return setError(`匯入失敗：${error.message}`)
    // 舊版的 Day3／Day4 試卷已改名為 MTA 模擬題 1、2，匯入新版後移除舊試卷
    if (data.exams?.some((e) => e.code === 'MTA1')) await supabase.from('its_exams').delete().in('code', ['D3', 'D4'])
    setResult(`ITS 匯入完成：${r.sections} 個小節、${r.questions} 題、${r.exams ?? 0} 回模擬試題。`)
    setData(null)
  }

  return (
    <div className="card">
      <h3>ITS 觀念選擇題</h3>
      <p className="muted small">內建 153 題原創觀念題：依 ITS Python 官方考試目標分成 6 個單元、15 個小節的練習題 105 題（每節 6～9 題），加上模擬試題專用 48 題，組成 4 回單元混合的模擬試題（每回 25 題）。每題都有解析。<br />MTA 模擬題：老師提供的講義共 73 題（填空題每個空格各算一題，共 136 題），組成「MTA 模擬題 1」「MTA 模擬題 2」與 6 個單元卷。</p>
      <button className="btn" onClick={() => loadBuiltin()}>載入 ITS 觀念題（15 小節＋4 回模擬試題）</button>
      <button className="btn" onClick={() => loadBuiltin('its_mta.json')}>載入 MTA 模擬題（模擬題 1、2＋6 個單元卷）</button>
      <label className="btn small file-btn">上傳 ITS JSON
        <input type="file" accept="application/json,.json" hidden onChange={async (e) => {
          const f = e.target.files?.[0]
          if (f) prepare(await f.text())
          e.target.value = ''
        }} />
      </label>
      {error && <p className="error">{error}</p>}
      {result && <p className="success">{result}</p>}
      {data && info && (
        <div className="its-import-preview">
          <p>ITS 匯入前預覽：{data.sections.length} 個小節、{data.questions.length} 題（新增 {info.newQ}、更新 {info.upd}）、{data.exams?.length ?? 0} 回模擬試題</p>
          <button className="btn primary" onClick={doImport} disabled={busy}>{busy ? '匯入中…' : '確認匯入 ITS 題目'}</button>
        </div>
      )}
    </div>
  )
}

// 只補上解題提示：不動題目內容與測資（之前已匯入、或管理員改過題目時使用）
function HintsOnly() {
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const run = async () => {
    setBusy(true)
    setMsg(null)
    let n = 0
    try {
      for (const b of BUILTIN) {
        const res = await fetch(`./bank/${b.file}`)
        const data = await res.json()
        const { data: c, error } = await supabase.rpc('import_hints', { payload: data })
        if (error) throw error
        n += c as number
      }
      setMsg({ ok: true, text: `已為 ${n} 題補上提示一、提示二（題目與測資沒有變動）` })
    } catch (e) {
      setMsg({ ok: false, text: `更新失敗：${(e as { message?: string }).message}（請確認已執行 011_hints_classes.sql）` })
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="hints-only">
      <button className="btn" onClick={run} disabled={busy}>{busy ? '更新中…' : '💡 只補上解題提示（不改題目）'}</button>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
    </div>
  )
}
