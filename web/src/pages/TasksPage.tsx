import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type { TaskRow } from '../lib/types'
import StatusBadge from '../components/StatusBadge'

interface TaskGroup {
  id: string
  title: string
  subtitle: string
  due_at: string | null
  assigned_at: string
  rows: TaskRow[]
}

// 學生首頁：老師指派的單元／題目，以及每題的完成狀態
export default function TasksPage() {
  const [rows, setRows] = useState<TaskRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [hideDone, setHideDone] = useState(false)

  useEffect(() => {
    supabase.rpc('my_tasks').then(({ data, error }) => {
      if (error) setError(errText(error))
      setRows((data as TaskRow[]) ?? [])
    })
  }, [])

  const groups = useMemo(() => {
    const map = new Map<string, TaskGroup>()
    for (const r of rows ?? []) {
      if (!map.has(r.assignment_id)) {
        map.set(r.assignment_id, {
          id: r.assignment_id,
          title: r.assignment_title || (r.is_unit_assignment ? `${r.unit_code} ${r.unit_title}` : `${r.question_code} ${r.question_title}`),
          subtitle: r.is_unit_assignment ? `整個單元 · ${r.unit_title}` : `單題 · ${r.unit_title}`,
          due_at: r.due_at,
          assigned_at: r.assigned_at,
          rows: [],
        })
      }
      map.get(r.assignment_id)!.rows.push(r)
    }
    return [...map.values()]
  }, [rows])

  if (error) return <div className="center-msg error">{error}</div>
  if (!rows) return <div className="center-msg">載入任務中…</div>
  if (!rows.length) return <div className="center-msg">老師還沒有指派題目給你，晚點再來看看。</div>

  // 同一題可能出現在多個指派裡，統計時以題目為單位
  const statusByQ = new Map(rows.map((r) => [r.question_id, r.status]))
  const totalQ = statusByQ.size
  const doneQ = [...statusByQ.values()].filter((s) => s === 'completed').length
  const pendingConfirm = [...statusByQ.values()].filter((s) => s === 'io_passed').length

  return (
    <div className="page">
      <div className="tasks-head">
        <h2>我的任務</h2>
        <label className="muted"><input type="checkbox" checked={hideDone} onChange={(e) => setHideDone(e.target.checked)} /> 隱藏已完成</label>
      </div>
      <div className="summary card">
        <div><strong className="big-num">{doneQ}</strong> / {totalQ} 題已完成</div>
        <div className="bar wide"><div className="bar-fill" style={{ width: `${totalQ ? (doneQ / totalQ) * 100 : 0}%` }} /></div>
        {pendingConfirm > 0 && <div className="muted">有 {pendingConfirm} 題已通過測資，記得進去確認後按「標記完成」。</div>}
      </div>

      {groups.map((g) => {
        const done = g.rows.filter((r) => r.status === 'completed').length
        const allDone = done === g.rows.length
        if (hideDone && allDone) return null
        const overdue = !allDone && isOverdue(g.due_at)
        return (
          <section key={g.id} className={`card task-card ${allDone ? 'all-done' : ''}`}>
            <div className="task-head">
              <div>
                <div className="task-title">{allDone ? '✅ ' : ''}{g.title}</div>
                <div className="muted small">
                  {g.subtitle} · 指派於 {fmtDate(g.assigned_at, false)}
                  {g.due_at && <> · <span className={overdue ? 'bad-text' : ''}>截止 {fmtDate(g.due_at)}{overdue ? '（已過期）' : ''}</span></>}
                </div>
              </div>
              <div className="task-count">{done} / {g.rows.length}</div>
            </div>
            <ul className="q-list task-list">
              {g.rows
                .filter((r) => !(hideDone && r.status === 'completed'))
                .map((r) => (
                  <li key={r.question_id}>
                    <Link to={`/q/${r.question_code}`}>
                      <span className="q-code">{r.question_code}</span>
                      <span className="grow">{r.question_title}</span>
                      <StatusBadge status={r.status} />
                    </Link>
                  </li>
                ))}
            </ul>
          </section>
        )
      })}
    </div>
  )
}
