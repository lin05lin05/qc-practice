import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Profile } from '../lib/types'
import { REPORT_STATUS_LABEL } from '../components/ReportButton'
import Mascot from '../components/Mascot'

type Status = 'open' | 'in_progress' | 'resolved'

interface Report {
  id: string
  reporter_id: string
  question_id: string | null
  its_question_id: string | null
  category: string
  message: string
  page: string | null
  status: Status
  admin_reply: string | null
  created_at: string
  updated_at: string
}

// 管理員：處理老師／學生的問題回報
export default function AdminReportsPage() {
  const { profile } = useAuth()
  const [reports, setReports] = useState<Report[]>([])
  const [people, setPeople] = useState<Profile[]>([])
  const [codes, setCodes] = useState<Map<string, string>>(new Map())
  const [itsCodes, setItsCodes] = useState<Map<string, string>>(new Map())
  const [filter, setFilter] = useState<Status | 'all'>('open')
  const [openId, setOpenId] = useState<string | null>(null)
  const [reply, setReply] = useState('')
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const load = useCallback(async () => {
    const [r, p, q, iq] = await Promise.all([
      supabase.from('reports').select('*').order('created_at', { ascending: false }),
      supabase.from('profiles').select('id, username, display_name, role'),
      supabase.from('questions').select('id, code'),
      supabase.from('its_questions').select('id, code'),
    ])
    setReports((r.data as Report[]) ?? [])
    setPeople((p.data as Profile[]) ?? [])
    setCodes(new Map(((q.data as { id: string; code: string }[]) ?? []).map((x) => [x.id, x.code])))
    setItsCodes(new Map(((iq.data as { id: string; code: string }[]) ?? []).map((x) => [x.id, x.code])))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const update = async (r: Report, status: Status) => {
    const { error } = await supabase.from('reports')
      .update({ status, admin_reply: reply.trim() || r.admin_reply, handled_by: profile!.id, updated_at: new Date().toISOString() })
      .eq('id', r.id)
    setMsg(error ? { ok: false, text: errText(error) } : { ok: true, text: status === 'resolved' ? '已標記為解決，回報者會看到回覆。' : '已更新。' })
    await load()
    if (!error && status === 'resolved') setOpenId(null)
  }

  const remove = async (r: Report) => {
    if (!confirm('確定刪除這則回報？')) return
    await supabase.from('reports').delete().eq('id', r.id)
    load()
  }

  const counts = {
    open: reports.filter((r) => r.status === 'open').length,
    in_progress: reports.filter((r) => r.status === 'in_progress').length,
    resolved: reports.filter((r) => r.status === 'resolved').length,
  }
  const shown = filter === 'all' ? reports : reports.filter((r) => r.status === filter)
  const roleLabel = { student: '學生', teacher: '老師', admin: '管理員' } as const

  return (
    <div className="page narrow">
      <div className="tasks-head">
        <h2>📮 問題回報</h2>
        <div className="seg">
          <button className={filter === 'open' ? 'on' : ''} onClick={() => setFilter('open')}>待處理（{counts.open}）</button>
          <button className={filter === 'in_progress' ? 'on' : ''} onClick={() => setFilter('in_progress')}>處理中（{counts.in_progress}）</button>
          <button className={filter === 'resolved' ? 'on' : ''} onClick={() => setFilter('resolved')}>已解決（{counts.resolved}）</button>
          <button className={filter === 'all' ? 'on' : ''} onClick={() => setFilter('all')}>全部</button>
        </div>
      </div>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
      {!shown.length && (
        <div className="card empty-state"><Mascot size={72} mood="happy" /><p className="muted">{filter === 'open' ? '沒有待處理的回報 🎉' : '沒有資料。'}</p></div>
      )}
      {shown.map((r) => {
        const who = people.find((p) => p.id === r.reporter_id)
        const code = r.question_id ? codes.get(r.question_id) : null
        const itsCode = r.its_question_id ? itsCodes.get(r.its_question_id) : null
        const isOpen = openId === r.id
        return (
          <section key={r.id} className="card report-card">
            <div className="report-item-head clickable" onClick={() => { setOpenId(isOpen ? null : r.id); setReply(r.admin_reply ?? ''); setMsg(null) }}>
              <span className={`status rs-${r.status}`}>{REPORT_STATUS_LABEL[r.status]}</span>
              <strong>{r.category}</strong>
              {code && <code>{code}</code>}
              {itsCode && <code>ITS {itsCode}</code>}
              <span className="muted small">{who ? `${who.display_name}（${roleLabel[who.role]}）` : '（帳號已刪除）'} · {fmtDate(r.created_at)}</span>
            </div>
            <p className="report-msg">{r.message}</p>
            {r.admin_reply && !isOpen && <div className="report-reply">回覆：{r.admin_reply}</div>}
            {isOpen && (
              <div className="report-actions">
                <div className="inline-form">
                  {code && <Link className="btn small" to={`/admin/q/${code}`}>✏️ 修改題目 {code}</Link>}
                  {code && <Link className="btn small" to={`/q/${code}`}>👀 查看題目頁</Link>}
                  {itsCode && <Link className="btn small" to={`/admin/its?q=${itsCode}`}>✏️ 修改 ITS 題目 {itsCode}</Link>}
                  {r.page && <span className="muted small">回報頁面：{r.page}</span>}
                </div>
                <textarea placeholder="回覆給回報者（例如：已修正範例輸出，謝謝回報！）" value={reply} onChange={(e) => setReply(e.target.value)} />
                <div className="inline-form">
                  <button className="btn" onClick={() => update(r, 'in_progress')}>標記處理中</button>
                  <button className="btn primary" onClick={() => update(r, 'resolved')}>回覆並標記已解決</button>
                  <button className="link-btn danger small" onClick={() => remove(r)}>刪除</button>
                </div>
              </div>
            )}
          </section>
        )
      })}
    </div>
  )
}
