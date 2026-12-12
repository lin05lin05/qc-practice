import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText } from '../lib/format'
import { OPTION_LETTERS, type ItsAnswer, type ItsQuestion, type ItsSection } from '../lib/its'
import ItsQuestionCard from '../components/ItsQuestionCard'

interface Draft {
  id?: string
  section_id: string
  code: string
  qtype: 'single' | 'multi'
  stem: string
  code_snippet: string
  options: string[]
  answer: number[]
  explanation: string
  is_published: boolean
  sort_order: number
}

// 管理員：ITS 題庫管理（修改題目、選項、答案、解析，開放／下架）
export default function ItsAdminPage() {
  const [params] = useSearchParams()
  const [sections, setSections] = useState<ItsSection[]>([])
  const [questions, setQuestions] = useState<ItsQuestion[]>([])
  const [answers, setAnswers] = useState<Map<string, ItsAnswer>>(new Map())
  const [openSec, setOpenSec] = useState<string | null>(null)
  const [draft, setDraft] = useState<Draft | null>(null)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    const [s, q, a] = await Promise.all([
      supabase.from('its_sections').select('*').order('sort_order'),
      supabase.from('its_questions').select('*').order('sort_order'),
      supabase.from('its_answers').select('*'),
    ])
    const err = s.error || q.error || a.error
    if (err) setMsg({ ok: false, text: errText(err) })
    setSections((s.data as ItsSection[]) ?? [])
    setQuestions((q.data as ItsQuestion[]) ?? [])
    setAnswers(new Map(((a.data as ItsAnswer[]) ?? []).map((x) => [x.question_id, x])))
    return { qs: (q.data as ItsQuestion[]) ?? [], as: new Map(((a.data as ItsAnswer[]) ?? []).map((x) => [x.question_id, x])) }
  }

  const edit = (q: ItsQuestion, as = answers) => {
    const a = as.get(q.id)
    setDraft({
      id: q.id, section_id: q.section_id, code: q.code, qtype: q.qtype, stem: q.stem, code_snippet: q.code_snippet ?? '',
      options: [...q.options], answer: a?.answer ?? [], explanation: a?.explanation ?? '', is_published: q.is_published, sort_order: q.sort_order,
    })
    setMsg(null)
    setTimeout(() => document.getElementById('its-editor')?.scrollIntoView({ behavior: 'smooth' }), 50)
  }

  useEffect(() => {
    load().then(({ qs, as }) => {
      // 從問題回報點「修改題目」過來：?q=題號
      const code = params.get('q')
      const q = code && qs.find((x) => x.code === code)
      if (q) {
        setOpenSec(q.section_id)
        edit(q, as)
      }
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const newQuestion = (s: ItsSection) => {
    const inSec = questions.filter((q) => q.section_id === s.id)
    const n = Math.max(0, ...inSec.map((q) => q.sort_order)) + 1
    let code = `${s.code}-${String(n).padStart(2, '0')}`
    while (questions.some((q) => q.code === code)) code += 'b'
    setDraft({ section_id: s.id, code, qtype: 'single', stem: '', code_snippet: '', options: ['', '', '', ''], answer: [], explanation: '', is_published: true, sort_order: n })
    setMsg(null)
    setTimeout(() => document.getElementById('its-editor')?.scrollIntoView({ behavior: 'smooth' }), 50)
  }

  const save = async () => {
    if (!draft) return
    const options = draft.options.map((o) => o.trimEnd())
    if (!draft.stem.trim()) return setMsg({ ok: false, text: '請填題目' })
    if (options.length < 2 || options.some((o) => !o.trim())) return setMsg({ ok: false, text: '至少兩個選項，而且不能空白' })
    if (!draft.answer.length) return setMsg({ ok: false, text: '請勾選正確答案' })
    if (draft.qtype === 'single' && draft.answer.length > 1) return setMsg({ ok: false, text: '單選題只能有一個正確答案' })
    if (draft.qtype === 'multi' && draft.answer.length < 2) return setMsg({ ok: false, text: '多選題至少要有兩個正確答案（只有一個請改成單選題）' })
    setBusy(true)
    const row = {
      section_id: draft.section_id, code: draft.code.trim(), qtype: draft.qtype, stem: draft.stem, code_snippet: draft.code_snippet.trim() ? draft.code_snippet : null,
      options, is_published: draft.is_published, sort_order: draft.sort_order,
    }
    const res = draft.id
      ? await supabase.from('its_questions').update(row).eq('id', draft.id).select('id').single()
      : await supabase.from('its_questions').insert(row).select('id').single()
    if (res.error) {
      setBusy(false)
      return setMsg({ ok: false, text: errText(res.error) })
    }
    const id = (res.data as { id: string }).id
    const e2 = (await supabase.from('its_answers').upsert({ question_id: id, answer: [...draft.answer].sort(), explanation: draft.explanation })).error
    setBusy(false)
    if (e2) return setMsg({ ok: false, text: errText(e2) })
    setMsg({ ok: true, text: `已儲存 ${row.code}` })
    setDraft({ ...draft, id })
    load()
  }

  const remove = async () => {
    if (!draft?.id || !confirm(`確定刪除 ${draft.code}？學生的作答紀錄會保留，但這題的錯題狀態會一起刪除。`)) return
    const { error } = await supabase.from('its_questions').delete().eq('id', draft.id)
    if (error) return setMsg({ ok: false, text: errText(error) })
    setMsg({ ok: true, text: `已刪除 ${draft.code}` })
    setDraft(null)
    load()
  }

  const toggleSection = async (s: ItsSection) => {
    const { error } = await supabase.from('its_sections').update({ is_published: !s.is_published }).eq('id', s.id)
    if (error) return setMsg({ ok: false, text: errText(error) })
    load()
  }

  const setOpt = (i: number, v: string) => draft && setDraft({ ...draft, options: draft.options.map((o, j) => (j === i ? v : o)) })
  const toggleAns = (i: number) => {
    if (!draft) return
    if (draft.qtype === 'single') return setDraft({ ...draft, answer: [i] })
    setDraft({ ...draft, answer: draft.answer.includes(i) ? draft.answer.filter((x) => x !== i) : [...draft.answer, i] })
  }
  const delOpt = (i: number) => draft && setDraft({
    ...draft, options: draft.options.filter((_, j) => j !== i),
    answer: draft.answer.filter((a) => a !== i).map((a) => (a > i ? a - 1 : a)),
  })

  const domains = [...new Set(sections.map((s) => s.domain_no))].sort((a, b) => a - b)

  return (
    <div className="page">
      <div className="tasks-head">
        <h2>ITS 題庫管理</h2>
        <span className="inline-form">
          <Link className="btn small" to="/its">👀 學生畫面預覽</Link>
          <Link className="btn small" to="/admin/import">⬆ 匯入 ITS 題庫</Link>
        </span>
      </div>
      <p className="muted small">共 {sections.length} 個小節、{questions.length} 題（其中 {questions.filter((q) => q.exam_only).length} 題為模擬試題專用，不會出現在小節練習）。小技巧：題目或選項裡想顯示成程式碼的字，前後加上一個反引號 ` 就好，例如 `print(x)`。如果選項是「程式的執行結果」（可能有好幾行），整段前後各加三個反引號 ```，學生看到的會是對齊整齊的程式字體，例如 ```3 5``` 會顯示成等寬的 3 5。</p>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
      {!sections.length && <div className="card">還沒有 ITS 題目，請先到「匯入題庫」載入內建的 ITS 觀念題。</div>}

      {domains.map((d) => (
        <section key={d} className="card">
          <h3>單元 {d}　{sections.find((s) => s.domain_no === d)!.domain_title}</h3>
          {sections.filter((s) => s.domain_no === d).map((s) => {
            const qs = questions.filter((q) => q.section_id === s.id)
            const open = openSec === s.id
            return (
              <div key={s.id} className="its-admin-sec">
                <div className="its-admin-head">
                  <button className="link-btn" onClick={() => setOpenSec(open ? null : s.id)}>{open ? '▾' : '▸'} <b>{s.code}</b> {s.title}</button>
                  <span className="muted small">{qs.length} 題</span>
                  <label className="check small"><input type="checkbox" checked={s.is_published} onChange={() => toggleSection(s)} /> 開放</label>
                </div>
                {open && (
                  <table className="data-table">
                    <tbody>
                      {qs.map((q) => (
                        <tr key={q.id} className={`clickable ${draft?.id === q.id ? 'selected' : ''}`} onClick={() => edit(q)}>
                          <td className="nowrap"><code>{q.code}</code></td>
                          <td className="its-stem-cell">{q.stem}</td>
                          <td className="nowrap small">{q.qtype === 'multi' ? '多選' : '單選'}　答案 {(answers.get(q.id)?.answer ?? []).map((a) => OPTION_LETTERS[a]).join('、')}</td>
                          <td className="nowrap small">{q.exam_only && <span className="status rs-resolved">模擬試題專用</span>} {q.is_published ? '' : <span className="status">下架</span>}</td>
                        </tr>
                      ))}
                      <tr><td colSpan={4}><button className="link-btn" onClick={() => newQuestion(s)}>＋ 在這節新增題目</button></td></tr>
                    </tbody>
                  </table>
                )}
              </div>
            )
          })}
        </section>
      ))}

      {draft && (
        <section className="card edit-form" id="its-editor">
          <div className="tasks-head">
            <h3>{draft.id ? `✏️ 修改 ${draft.code}` : '＋ 新增題目'}</h3>
            <button className="link-btn" onClick={() => setDraft(null)}>關閉</button>
          </div>
          <div className="two-col">
            <div>
              <label className="field">題號<input value={draft.code} onChange={(e) => setDraft({ ...draft, code: e.target.value })} /></label>
              <label className="field">題型
                <select value={draft.qtype} onChange={(e) => setDraft({ ...draft, qtype: e.target.value as Draft['qtype'], answer: e.target.value === 'single' ? draft.answer.slice(0, 1) : draft.answer })}>
                  <option value="single">單選題</option>
                  <option value="multi">多選題（題目請寫明「選兩項」等）</option>
                </select>
              </label>
              <label className="field">題目<textarea value={draft.stem} onChange={(e) => setDraft({ ...draft, stem: e.target.value })} /></label>
              <label className="field">程式碼（可空）<textarea className="mono" rows={5} value={draft.code_snippet} onChange={(e) => setDraft({ ...draft, code_snippet: e.target.value })} /></label>
              <div className="field">選項（勾選 = 正確答案）
                {draft.options.map((o, i) => (
                  <div key={i} className="its-opt-edit">
                    <input type={draft.qtype === 'single' ? 'radio' : 'checkbox'} checked={draft.answer.includes(i)} onChange={() => toggleAns(i)} title="正確答案" />
                    <b>{OPTION_LETTERS[i]}</b>
                    <input value={o} onChange={(e) => setOpt(i, e.target.value)} />
                    {draft.options.length > 2 && <button className="link-btn danger small" onClick={() => delOpt(i)}>刪除</button>}
                  </div>
                ))}
                {draft.options.length < 8 && <button className="link-btn small" onClick={() => setDraft({ ...draft, options: [...draft.options, ''] })}>＋ 新增選項</button>}
              </div>
              <label className="field">解析<textarea value={draft.explanation} onChange={(e) => setDraft({ ...draft, explanation: e.target.value })} /></label>
              <label className="check"><input type="checkbox" checked={draft.is_published} onChange={(e) => setDraft({ ...draft, is_published: e.target.checked })} /> 開放給學生</label>
            </div>
            <div>
              <p className="muted small">學生看到的樣子（含解析）：</p>
              <ItsQuestionCard
                q={{ id: 'preview', section_id: draft.section_id, code: draft.code, qtype: draft.qtype, stem: draft.stem || '（題目）', code_snippet: draft.code_snippet.trim() ? draft.code_snippet : null, options: draft.options.map((o) => o || '（空白選項）'), sort_order: 0, is_published: true }}
                index={draft.sort_order} chosen={[]} answer={draft.answer} explanation={draft.explanation} correct />
            </div>
          </div>
          <div className="save-bar">
            {draft.id && <button className="link-btn danger" onClick={remove}>刪除這題</button>}
            <button className="btn primary" onClick={save} disabled={busy}>{busy ? '儲存中…' : '💾 儲存'}</button>
          </div>
        </section>
      )}
    </div>
  )
}
