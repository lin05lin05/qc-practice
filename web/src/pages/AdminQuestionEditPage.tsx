import { outputsMatch } from '../runner/compare'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText } from '../lib/format'
import type { CompareMode, IoMode, Question, Solution, TestCase } from '../lib/types'
import { runner } from '../runner/runnerClient'

interface EditCase {
  id?: string
  input: string
  expected_output: string
  is_sample: boolean
  compare: CompareMode
  files_before: string // JSON 文字，方便編輯
  files_after: string
}

const toEdit = (t: TestCase): EditCase => ({
  id: t.id, input: t.input, expected_output: t.expected_output, is_sample: t.is_sample, compare: t.compare,
  files_before: t.files_before ? JSON.stringify(t.files_before, null, 2) : '',
  files_after: t.files_after ? JSON.stringify(t.files_after, null, 2) : '',
})

// 管理員修改題目：內容、測資、參考解答。可以用參考解答自動產生預期輸出，避免手打錯字。
export default function AdminQuestionEditPage() {
  const { code = '' } = useParams()
  const [q, setQ] = useState<Question | null>(null)
  const [cases, setCases] = useState<EditCase[]>([])
  const [removed, setRemoved] = useState<string[]>([])
  const [sol, setSol] = useState<Solution | null>(null)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    ;(async () => {
      const { data } = await supabase.from('questions').select('*').eq('code', code).maybeSingle()
      if (!data) return setNotFound(true)
      const qq = data as Question
      setQ(qq)
      const [t, s] = await Promise.all([
        supabase.from('test_cases').select('*').eq('question_id', qq.id).order('is_sample', { ascending: false }).order('sort_order'),
        supabase.from('question_solutions').select('*').eq('question_id', qq.id).maybeSingle(),
      ])
      setCases(((t.data as TestCase[]) ?? []).map(toEdit))
      setSol((s.data as Solution) ?? { question_id: qq.id, code: '', note: '此解答僅為其中一種解題方式，供參考。' })
    })()
  }, [code])

  if (notFound) return <div className="center-msg">找不到題目 {code}。</div>
  if (!q || !sol) return <div className="center-msg">載入中…</div>

  const setCase = (i: number, patch: Partial<EditCase>) => setCases(cases.map((c, j) => (j === i ? { ...c, ...patch } : c)))
  const parseFiles = (s: string, label: string) => {
    if (!s.trim()) return null
    try {
      const v = JSON.parse(s)
      if (typeof v !== 'object' || Array.isArray(v)) throw new Error()
      return v as Record<string, string>
    } catch {
      throw new Error(`${label} 不是正確的格式，請寫成 {"檔名": "內容"}`)
    }
  }

  // 用參考解答重跑，產生（或檢查）每筆測資的預期輸出
  const generate = async (onlyCheck: boolean) => {
    setMsg(null)
    if (!sol.code.trim()) return setMsg({ ok: false, text: '請先填參考解答' })
    setBusy(true)
    try {
      const fb = cases.map((c, i) => parseFiles(c.files_before, `第 ${i + 1} 筆的執行前檔案`))
      const faNames = cases.map((c, i) => Object.keys(parseFiles(c.files_after, `第 ${i + 1} 筆的執行後檔案`) ?? {}))
      const res = await runner.run(sol.code, q.io_mode, cases.map((c, i) => ({ input: c.input, filesBefore: fb[i], filesAfter: faNames[i] })))
      const errIdx = res.findIndex((r) => r?.error_type)
      if (errIdx >= 0) throw new Error(`參考解答在第 ${errIdx + 1} 筆測資出錯：${res[errIdx].stderr}`)
      if (onlyCheck) {
        const diff = cases.map((c, i) => (outputsMatch(res[i].stdout, c.expected_output, c.compare) ? null : i + 1)).filter(Boolean)
        setMsg(diff.length ? { ok: false, text: `第 ${diff.join('、')} 筆測資的預期輸出和參考解答跑出來的不一樣` } : { ok: true, text: '全部測資都和參考解答的輸出一致 ✓' })
      } else {
        setCases(cases.map((c, i) => ({
          ...c,
          expected_output: res[i].stdout,
          files_after: faNames[i].length ? JSON.stringify(res[i].files, null, 2) : c.files_after,
        })))
        setMsg({ ok: true, text: '已用參考解答產生所有預期輸出，確認後記得按「儲存」。' })
      }
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message })
    } finally {
      setBusy(false)
    }
  }

  const save = async () => {
    setMsg(null)
    if (!cases.some((c) => c.is_sample)) return setMsg({ ok: false, text: '至少要有一筆範例測資' })
    setBusy(true)
    try {
      const rows = cases.map((c, i) => ({
        ...(c.id ? { id: c.id } : {}),
        question_id: q.id, input: c.input, expected_output: c.expected_output, is_sample: c.is_sample, compare: c.compare,
        files_before: parseFiles(c.files_before, `第 ${i + 1} 筆的執行前檔案`),
        files_after: parseFiles(c.files_after, `第 ${i + 1} 筆的執行後檔案`),
        sort_order: i,
      }))
      const e1 = (await supabase.from('questions').update({
        title: q.title, description_md: q.description_md, input_spec: q.input_spec, output_spec: q.output_spec,
        io_mode: q.io_mode, is_published: q.is_published, updated_at: new Date().toISOString(),
      }).eq('id', q.id)).error
      if (e1) throw e1
      const e2 = (await supabase.from('question_solutions').upsert({ question_id: q.id, code: sol.code, note: sol.note, updated_at: new Date().toISOString() })).error
      if (e2) throw e2
      if (removed.length) {
        const e3 = (await supabase.from('test_cases').delete().in('id', removed)).error
        if (e3) throw e3
      }
      for (const r of rows) {
        const e4 = r.id
          ? (await supabase.from('test_cases').update(r).eq('id', r.id)).error
          : (await supabase.from('test_cases').insert(r)).error
        if (e4) throw e4
      }
      const { data } = await supabase.from('test_cases').select('*').eq('question_id', q.id).order('is_sample', { ascending: false }).order('sort_order')
      setCases(((data as TestCase[]) ?? []).map(toEdit))
      setRemoved([])
      setMsg({ ok: true, text: '已儲存，學生重新整理題目頁就會看到新的內容。' })
    } catch (e) {
      setMsg({ ok: false, text: e instanceof Error ? e.message : errText(e as { message?: string }) })
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page">
      <div className="tasks-head">
        <h2>✏️ 修改題目 {q.code}</h2>
        <span className="inline-form">
          <Link className="btn small" to={`/q/${q.code}`}>👀 查看題目頁</Link>
          <Link className="btn small" to="/admin/reports">📮 回問題回報</Link>
        </span>
      </div>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}

      <section className="card edit-form">
        <h3 style={{ marginTop: 0 }}>題目內容</h3>
        <label className="field">標題<input value={q.title} onChange={(e) => setQ({ ...q, title: e.target.value })} /></label>
        <label className="field">題目說明<textarea rows={6} value={q.description_md} onChange={(e) => setQ({ ...q, description_md: e.target.value })} /></label>
        <div className="two-col">
          <label className="field">輸入說明<input value={q.input_spec ?? ''} onChange={(e) => setQ({ ...q, input_spec: e.target.value })} /></label>
          <label className="field">輸出說明<input value={q.output_spec ?? ''} onChange={(e) => setQ({ ...q, output_spec: e.target.value })} /></label>
        </div>
        <div className="inline-form">
          <label className="field inline">輸入模式
            <select value={q.io_mode} onChange={(e) => setQ({ ...q, io_mode: e.target.value as IoMode })}>
              <option value="separate">分開式（一般）</option>
              <option value="interactive">互動式（提示字與輸入值都算輸出）</option>
            </select>
          </label>
          <label className="check"><input type="checkbox" checked={q.is_published} onChange={(e) => setQ({ ...q, is_published: e.target.checked })} /> 開放給學生（取消勾選可暫時下架）</label>
        </div>
      </section>

      <section className="card edit-form">
        <h3 style={{ marginTop: 0 }}>參考解答</h3>
        <textarea className="mono" rows={10} value={sol.code} onChange={(e) => setSol({ ...sol, code: e.target.value })} spellCheck={false} />
        <label className="field">解答備註（第一行固定顯示「僅供參考」，之後每行會顯示在老師端）<textarea rows={2} value={sol.note} onChange={(e) => setSol({ ...sol, note: e.target.value })} /></label>
      </section>

      <section className="card edit-form">
        <div className="tasks-head">
          <h3 style={{ margin: 0 }}>測資（{cases.length}）</h3>
          <span className="inline-form">
            <button className="btn small" onClick={() => generate(true)} disabled={busy}>🔍 用參考解答檢查</button>
            <button className="btn small" onClick={() => generate(false)} disabled={busy}>✨ 用參考解答產生預期輸出</button>
          </span>
        </div>
        {cases.map((c, i) => (
          <div key={c.id ?? `new-${i}`} className="case-edit">
            <div className="inline-form">
              <strong>第 {i + 1} 筆</strong>
              <label className="check"><input type="checkbox" checked={c.is_sample} onChange={(e) => setCase(i, { is_sample: e.target.checked })} /> 範例（學生看得到）</label>
              <select value={c.compare} onChange={(e) => setCase(i, { compare: e.target.value as CompareMode })}>
                <option value="normalized">比對：忽略行尾空白</option>
                <option value="strict">比對：完全一致</option>
                <option value="tokens">比對：忽略所有空白</option>
              </select>
              <button className="link-btn danger small" onClick={() => { if (c.id) setRemoved([...removed, c.id]); setCases(cases.filter((_, j) => j !== i)) }}>刪除這筆</button>
            </div>
            <div className="two-col">
              <label className="field">輸入<textarea className="mono" rows={4} value={c.input} onChange={(e) => setCase(i, { input: e.target.value })} spellCheck={false} /></label>
              <label className="field">預期輸出<textarea className="mono" rows={4} value={c.expected_output} onChange={(e) => setCase(i, { expected_output: e.target.value })} spellCheck={false} /></label>
            </div>
            {(c.files_before || c.files_after) && (
              <div className="two-col">
                <label className="field">執行前的檔案（JSON）<textarea className="mono" rows={3} value={c.files_before} onChange={(e) => setCase(i, { files_before: e.target.value })} spellCheck={false} /></label>
                <label className="field">執行後要檢查的檔案（JSON）<textarea className="mono" rows={3} value={c.files_after} onChange={(e) => setCase(i, { files_after: e.target.value })} spellCheck={false} /></label>
              </div>
            )}
          </div>
        ))}
        <button className="btn" onClick={() => setCases([...cases, { input: '', expected_output: '', is_sample: false, compare: 'normalized', files_before: cases[0]?.files_before ?? '', files_after: '' }])}>＋ 新增一筆測資</button>
      </section>

      <div className="save-bar">
        <button className="btn primary" onClick={save} disabled={busy}>{busy ? '處理中…' : '💾 儲存全部修改'}</button>
      </div>
    </div>
  )
}
