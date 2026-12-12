import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import Mascot from './Mascot'

export const REPORT_CATEGORIES = ['題目內容', '測資或答案', '網站操作', '帳號登入', '其他'] as const

interface MyReport {
  id: string
  category: string
  message: string
  status: 'open' | 'in_progress' | 'resolved'
  admin_reply: string | null
  created_at: string
  question_id: string | null
  code?: string
}

export const REPORT_STATUS_LABEL = { open: '待處理', in_progress: '處理中', resolved: '已解決' } as const

// 右下角的「回報問題」按鈕：老師、學生在任何頁面都能回報給管理員
export default function ReportButton() {
  const { profile } = useAuth()
  const loc = useLocation()
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<'new' | 'mine'>('new')
  const [category, setCategory] = useState<string>('題目內容')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [mine, setMine] = useState<MyReport[]>([])
  const [itsCode, setItsCode] = useState('')
  const onIts = loc.pathname.startsWith('/its')

  // ITS 題目卡上的「回報這題」會發出 open-report 事件並帶題號
  useEffect(() => {
    const h = (e: Event) => {
      setItsCode((e as CustomEvent<{ itsCode?: string }>).detail?.itsCode ?? '')
      setTab('new')
      setOpen(true)
    }
    window.addEventListener('open-report', h)
    return () => window.removeEventListener('open-report', h)
  }, [])

  // 按 Esc 關閉
  useEffect(() => {
    if (!open) return
    const k = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', k)
    return () => window.removeEventListener('keydown', k)
  }, [open])

  // 目前頁面若是某一題，自動帶入題號
  const m = loc.pathname.match(/^\/(?:q|review\/[^/]+)\/([A-Za-z0-9]+)$/)
  const questionCode = m?.[1] ?? null

  const loadMine = async () => {
    const { data } = await supabase
      .from('reports')
      .select('id, category, message, status, admin_reply, created_at, question_id')
      .eq('reporter_id', profile!.id)
      .order('created_at', { ascending: false })
    const list = (data as MyReport[]) ?? []
    const ids = [...new Set(list.map((r) => r.question_id).filter(Boolean))] as string[]
    if (ids.length) {
      const { data: qs } = await supabase.from('questions').select('id, code').in('id', ids)
      const map = new Map(((qs as { id: string; code: string }[]) ?? []).map((q) => [q.id, q.code]))
      list.forEach((r) => (r.code = r.question_id ? map.get(r.question_id) : undefined))
    }
    setMine(list)
  }

  useEffect(() => {
    if (open && tab === 'mine') loadMine()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, tab])

  useEffect(() => {
    if (open) {
      setMsg(null)
      setCategory(questionCode || onIts ? '題目內容' : '網站操作')
    }
  }, [open, questionCode, onIts])

  if (!profile || profile.role === 'admin') return null

  const submit = async () => {
    if (!message.trim()) return setMsg({ ok: false, text: '請描述一下遇到的問題' })
    setBusy(true)
    let questionId: string | null = null
    if (questionCode) {
      const { data } = await supabase.from('questions').select('id').eq('code', questionCode).maybeSingle()
      questionId = (data as { id: string } | null)?.id ?? null
    }
    let itsId: string | null = null
    if (onIts && itsCode.trim()) {
      const { data } = await supabase.from('its_questions').select('id').eq('code', itsCode.trim()).maybeSingle()
      itsId = (data as { id: string } | null)?.id ?? null
      if (!itsId) {
        setBusy(false)
        return setMsg({ ok: false, text: `找不到 ITS 題號 ${itsCode.trim()}（題號在每題左上角，例如 1-2-03）` })
      }
    }
    const { error } = await supabase.from('reports').insert({
      reporter_id: profile.id, question_id: questionId, its_question_id: itsId, category, message: message.trim(),
      page: `#${loc.pathname}`,
    })
    setBusy(false)
    if (error) return setMsg({ ok: false, text: errText(error) })
    window.dispatchEvent(new Event('report-sent'))
    setMessage('')
    setItsCode('')
    setMsg({ ok: true, text: '已送出，管理員會盡快處理，可以在「我的回報」看到回覆。' })
  }

  return (
    <>
      <button className="report-fab" onClick={() => setOpen(true)} title="回報問題給管理員">
        <Mascot size={30} mood="think" />
        <span>回報問題</span>
      </button>
      {open && (
        <div className="modal-backdrop" onClick={() => setOpen(false)}>
          <div className="modal card" onClick={(e) => e.stopPropagation()}>
            <div className="modal-head">
              <h3>📮 回報問題給管理員</h3>
              <button className="link-btn" onClick={() => setOpen(false)} aria-label="關閉">✕</button>
            </div>
            <div className="seg">
              <button className={tab === 'new' ? 'on' : ''} onClick={() => setTab('new')}>新回報</button>
              <button className={tab === 'mine' ? 'on' : ''} onClick={() => setTab('mine')}>我的回報</button>
            </div>
            {tab === 'new' ? (
              <div className="report-form">
                {questionCode && <p className="muted small">會一併附上目前的題目：<code>{questionCode}</code></p>}
                {onIts && (
                  <label className="field">ITS 題號（可空，題號在每題左上角，例如 1-2-03）
                    <input value={itsCode} onChange={(e) => setItsCode(e.target.value)} placeholder="1-2-03" />
                  </label>
                )}
                <label className="field">
                  問題類型
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    {REPORT_CATEGORIES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                </label>
                <label className="field">
                  說明
                  <textarea
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    maxLength={2000}
                    placeholder="例如：範例輸出第 2 行好像多了一個空格；或是按下提交後一直沒有反應"
                  />
                </label>
                {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
                <button className="btn primary" onClick={submit} disabled={busy}>{busy ? '送出中…' : '送出回報'}</button>
              </div>
            ) : (
              <div className="report-list">
                {!mine.length && <p className="muted">還沒有回報紀錄。</p>}
                {mine.map((r) => (
                  <div key={r.id} className="report-item">
                    <div className="report-item-head">
                      <span className={`status rs-${r.status}`}>{REPORT_STATUS_LABEL[r.status]}</span>
                      <span className="small">{r.category}{r.code && <> · <code>{r.code}</code></>}</span>
                      <span className="muted small">{fmtDate(r.created_at)}</span>
                    </div>
                    <div className="small">{r.message}</div>
                    {r.admin_reply && <div className="report-reply">管理員回覆：{r.admin_reply}</div>}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </>
  )
}
