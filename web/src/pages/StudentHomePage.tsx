import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type { TaskRow } from '../lib/types'
import type { ItsAttempt, ItsSection } from '../lib/its'
import ItsAssignedList from '../components/ItsAssignedList'
import { StudentExams } from './TqcExamsPage'
import Mascot from '../components/Mascot'

interface TqcGroup { key: string; title: string; due: string | null; total: number; todo: TaskRow[] }

// 學生首頁：所有還沒完成的指派（TQC 上機題 + ITS 觀念題）
export default function StudentHomePage() {
  const { profile } = useAuth()
  const [tqc, setTqc] = useState<TqcGroup[] | null>(null)
  const [its, setIts] = useState<{ attempts: ItsAttempt[]; sections: ItsSection[] } | null>(null)
  const [itsTodo, setItsTodo] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!profile) return
    supabase.rpc('my_tasks').then(({ data, error }) => {
      if (error) return setError(errText(error))
      const rows = (data as TaskRow[]) ?? []
      const map = new Map<string, TqcGroup>()
      for (const r of rows) {
        const key = r.assignment_id
        const g = map.get(key) ?? { key, title: r.assignment_title || (r.is_unit_assignment ? `${r.unit_code} ${r.unit_title}` : `${r.question_code} ${r.question_title}`), due: r.due_at, total: 0, todo: [] }
        g.total++
        if (r.status !== 'completed' && !g.todo.some((t) => t.question_id === r.question_id)) g.todo.push(r)
        map.set(key, g)
      }
      // 同一題被不同指派重複指派時，只要完成就不再列出
      const doneQ = new Set(rows.filter((r) => r.status === 'completed').map((r) => r.question_id))
      const list = [...map.values()].map((g) => ({ ...g, todo: g.todo.filter((t) => !doneQ.has(t.question_id)).sort((a, b) => a.question_code.localeCompare(b.question_code)) }))
      setTqc(list.filter((g) => g.todo.length))
    })
    Promise.all([
      supabase.from('its_attempts').select('*').eq('student_id', profile.id),
      supabase.from('its_sections').select('*').order('sort_order'),
    ]).then(([a, s]) => setIts({ attempts: (a.data as ItsAttempt[]) ?? [], sections: (s.data as ItsSection[]) ?? [] }))
  }, [profile])

  if (error) return <div className="center-msg error">{error}</div>
  if (!tqc || !its) return <div className="center-msg">載入中…</div>
  const tqcTodo = tqc.reduce((n, g) => n + g.todo.length, 0)
  const allDone = tqcTodo === 0 && itsTodo === 0

  return (
    <div className="page narrow student-home">
      <div className="its-hero card">
        <Mascot size={88} mood={allDone ? 'happy' : 'normal'} />
        <div>
          <h2>嗨，{profile?.display_name}！</h2>
          <p className="muted">{allDone ? '老師指派的題目全部完成了，太棒了！可以去做做 ITS 模擬試題挑戰一下。' : '下面是老師指派、你還沒完成的題目，加油！'}</p>
        </div>
        <div className="its-hero-stats">
          <div className={tqcTodo ? 'bad' : ''}><b>{tqcTodo}</b><span>題 TQC 未完成</span></div>
          <div className={itsTodo ? 'bad' : ''}><b>{itsTodo ?? '…'}</b><span>項 ITS 未完成</span></div>
        </div>
      </div>

      <section className="card">
        <div className="tasks-head">
          <h3 style={{ margin: 0 }}>🔨 TQC 上機題（未完成）</h3>
          <Link className="link-btn" to="/tqc">看全部上機任務 →</Link>
        </div>
        {!tqc.length && <p className="muted">沒有未完成的上機題 🎉</p>}
        {tqc.map((g) => (
          <div key={g.key} className="home-group">
            <div className="home-group-head">
              <b>{g.title}</b>
              <span className="muted small">還有 {g.todo.length} 題{g.due ? ` ・ ` : ''}</span>
              {g.due && <span className={`small ${isOverdue(g.due) ? 'bad-text' : 'muted'}`}>{isOverdue(g.due) ? '已過期 ' : '截止 '}{fmtDate(g.due)}</span>}
            </div>
            <ul className="q-list">
              {g.todo.map((t) => (
                <li key={t.question_id}>
                  <Link to={`/q/${t.question_code}`}>
                    <span className="q-code">{t.question_code}</span>
                    <span className="grow">{t.question_title}</span>
                    <span className={`status cell-${t.status === 'not_started' ? 'not_started' : 'in_progress'}`}>{t.status === 'not_started' ? '未開始' : '進行中'}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </section>

      <StudentExams compact />
      <ItsAssignedList attempts={its.attempts} sections={its.sections} todoOnly onCount={setItsTodo} />
    </div>
  )
}
