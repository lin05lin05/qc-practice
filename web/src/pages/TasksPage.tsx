import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type { ProgressStatus, ReviewStatus, TaskRow } from '../lib/types'
import StatusBadge from '../components/StatusBadge'
import Mascot from '../components/Mascot'
import { StudentExams } from './TqcExamsPage'

interface TaskQuestion {
  id: string
  code: string
  title: string
  sort: number
  status: ProgressStatus
  review: ReviewStatus
  due_at: string | null // 多個指派時取最早的截止時間
}

interface UnitGroup {
  code: string
  title: string
  questions: TaskQuestion[]
}

// 學生首頁：依單元列出被指派的題目與完成狀態
export default function TasksPage() {
  const [rows, setRows] = useState<TaskRow[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<Record<string, boolean>>({})

  useEffect(() => {
    supabase.rpc('my_tasks').then(({ data, error }) => {
      if (error) setError(errText(error))
      setRows((data as TaskRow[]) ?? [])
    })
  }, [])

  const units = useMemo(() => {
    const map = new Map<string, UnitGroup>()
    for (const raw of rows ?? []) {
      // 舊流程留下的「通過測資」也算已完成
      const r = raw.status === 'io_passed' ? { ...raw, status: 'completed' as ProgressStatus } : raw
      if (!map.has(r.unit_code)) map.set(r.unit_code, { code: r.unit_code, title: r.unit_title, questions: [] })
      const u = map.get(r.unit_code)!
      const q = u.questions.find((x) => x.id === r.question_id)
      if (!q) {
        u.questions.push({
          id: r.question_id, code: r.question_code, title: r.question_title, sort: r.question_sort,
          status: r.status, review: r.review ?? 'unreviewed', due_at: r.due_at,
        })
      } else if (r.due_at && (!q.due_at || r.due_at < q.due_at)) {
        q.due_at = r.due_at
      }
    }
    const list = [...map.values()].sort((a, b) => a.code.localeCompare(b.code, undefined, { numeric: true }))
    list.forEach((u) => u.questions.sort((a, b) => a.sort - b.sort))
    return list
  }, [rows])

  if (error) return <div className="center-msg error">{error}</div>
  if (!rows) return <div className="center-msg">載入中…</div>
  if (!rows.length)
    return (
      <div className="page narrow">
        <StudentExams compact />
        <div className="center-msg">
          <Mascot size={110} mood="think" />
          <p>老師還沒有指派練習題給你，晚點再來看看～</p>
        </div>
      </div>
    )

  const all = units.flatMap((u) => u.questions)
  const done = all.filter((q) => q.status === 'completed').length
  const needFix = all.filter((q) => q.review === 'needs_revision').length

  return (
    <div className="page narrow">
      <div className="tasks-head">
        <h2>🔨 TQC 實戰工坊 <span className="muted small">老師指派的上機題</span></h2>
        <span className="muted">已完成 <strong className="ok-text">{done}</strong> / {all.length} 題</span>
      </div>
      <StudentExams compact />
      {needFix > 0 && <p className="comment-box needs">老師退回了 {needFix} 題要你修改，點進去可以看到評語。</p>}
      {all.length > 0 && done === all.length && (
        <div className="all-done-banner"><Mascot size={64} mood="happy" /><span>全部完成了，好厲害！</span></div>
      )}

      {units.map((u) => {
        const uDone = u.questions.filter((q) => q.status === 'completed').length
        const allDone = uDone === u.questions.length
        const isOpen = open[u.code] ?? !allDone
        return (
          <section key={u.code} className="card unit-card">
            <button className="unit-head" onClick={() => setOpen({ ...open, [u.code]: !isOpen })}>
              <span className="unit-code">{u.code}</span>
              <span className="unit-title">{u.title}</span>
              <span className="bar"><span className="bar-fill" style={{ width: `${(uDone / u.questions.length) * 100}%` }} /></span>
              <span className="muted task-count">{uDone}/{u.questions.length}</span>
              <span className="chev">{isOpen ? '▾' : '▸'}</span>
            </button>
            {isOpen && (
              <ul className="q-list">
                {u.questions.map((q) => {
                  const late = q.status !== 'completed' && isOverdue(q.due_at)
                  return (
                    <li key={q.id}>
                      <Link to={`/q/${q.code}`}>
                        <span className="q-code">{q.code}</span>
                        <span className="grow">{q.title}</span>
                        {q.due_at && q.status !== 'completed' && (
                          <span className={`small ${late ? 'bad-text' : 'muted'}`}>{late ? '已過期 ' : '截止 '}{fmtDate(q.due_at)}</span>
                        )}
                        <StatusBadge status={q.status} review={q.review} />
                      </Link>
                    </li>
                  )
                })}
              </ul>
            )}
          </section>
        )
      })}
    </div>
  )
}
