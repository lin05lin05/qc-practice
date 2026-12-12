import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import { REPORT_STATUS_LABEL } from '../components/ReportButton'
import Mascot from '../components/Mascot'

interface Row {
  id: string
  category: string
  message: string
  status: 'open' | 'in_progress' | 'resolved'
  admin_reply: string | null
  created_at: string
  updated_at?: string
  question_id: string | null
  its_question_id: string | null
}

// 我的回報：自己回報過的問題、處理狀態與管理員的回覆
export default function MyReportsPage() {
  const { profile } = useAuth()
  const [rows, setRows] = useState<Row[] | null>(null)
  const [codes, setCodes] = useState<Map<string, string>>(new Map())
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    if (!profile) return
    const { data, error } = await supabase.from('reports').select('*').eq('reporter_id', profile.id).order('created_at', { ascending: false })
    if (error) return setError(errText(error))
    const list = (data as Row[]) ?? []
    const qids = list.map((r) => r.question_id).filter((x): x is string => !!x)
    const iids = list.map((r) => r.its_question_id).filter((x): x is string => !!x)
    const m = new Map<string, string>()
    if (qids.length) ((await supabase.from('questions').select('id, code').in('id', qids)).data ?? []).forEach((q) => m.set(q.id as string, q.code as string))
    if (iids.length) ((await supabase.from('its_questions').select('id, code').in('id', iids)).data ?? []).forEach((q) => m.set(q.id as string, `ITS ${q.code}`))
    setCodes(m)
    setRows(list)
  }
  useEffect(() => {
    load()
    // 送出新回報後重新整理
    const h = () => setTimeout(load, 800)
    window.addEventListener('report-sent', h)
    return () => window.removeEventListener('report-sent', h)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile])

  if (error) return <div className="center-msg error">{error}</div>
  if (!rows) return <div className="center-msg">載入中…</div>
  const replied = rows.filter((r) => r.admin_reply).length
  return (
    <div className="page narrow">
      <div className="tasks-head">
        <h2>💬 我的回報</h2>
        <button className="btn primary" onClick={() => window.dispatchEvent(new CustomEvent('open-report', { detail: {} }))}>＋ 回報新問題</button>
      </div>
      <p className="muted">發現題目或網站有問題，可以在這裡回報給管理員；管理員回覆後會顯示在下面。{replied ? `（已有 ${replied} 則回覆）` : ''}</p>
      {!rows.length && (
        <div className="card empty-state"><Mascot size={72} /><p className="muted">還沒有回報過問題。</p></div>
      )}
      {rows.map((r) => {
        const code = (r.question_id && codes.get(r.question_id)) || (r.its_question_id && codes.get(r.its_question_id)) || null
        return (
          <section key={r.id} className="card report-card">
            <div className="report-item-head">
              <span className={`status rs-${r.status}`}>{REPORT_STATUS_LABEL[r.status]}</span>
              <b>{r.category}</b>
              {code && <code>{code}</code>}
              <span className="muted small">{fmtDate(r.created_at)}</span>
            </div>
            <p className="report-msg">{r.message}</p>
            {r.admin_reply
              ? <div className="report-reply"><b>管理員回覆：</b>{r.admin_reply}</div>
              : <p className="muted small">管理員還沒有回覆。</p>}
          </section>
        )
      })}
    </div>
  )
}
