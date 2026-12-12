import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { fmtDate } from '../lib/format'
import { assignmentResult, type ItsAssignment, type ItsAttempt, type ItsExam, type ItsSection } from '../lib/its'

// 學生：老師指派的 ITS 小節／模擬試題
export default function ItsAssignedList({ attempts, sections }: { attempts: ItsAttempt[]; sections: ItsSection[] }) {
  const { profile } = useAuth()
  const [list, setList] = useState<ItsAssignment[] | null>(null)
  const [exams, setExams] = useState<ItsExam[]>([])
  useEffect(() => {
    Promise.all([
      supabase.from('its_assignments').select('*').order('created_at', { ascending: false }),
      supabase.from('its_exams').select('*'),
    ]).then(([a, e]) => {
      setList((a.data as ItsAssignment[]) ?? [])
      setExams((e.data as ItsExam[]) ?? [])
    })
  }, [])
  if (!list || !list.length || !profile) return null
  const now = new Date().toISOString()
  const rows = list.map((a) => {
    const sec = sections.find((s) => s.id === a.section_id)
    const ex = exams.find((x) => x.id === a.exam_id)
    return { a, sec, ex, res: assignmentResult(a, attempts, profile.id) }
  }).filter((r) => r.sec || r.ex)
  const todo = rows.filter((r) => !r.res).length
  return (
    <section className="card its-assigned">
      <h3>📌 老師指派 <span className="muted small">{todo ? `還有 ${todo} 項沒完成` : '全部完成了！'}</span></h3>
      <ul className="its-assigned-list">
        {rows.map(({ a, sec, ex, res }) => {
          const late = !res && a.due_at && a.due_at < now
          return (
            <li key={a.id} className={res ? 'done' : ''}>
              <span className={`status ${res ? 'cell-completed' : late ? 'cell-needs_revision' : 'cell-not_started'}`}>{res ? '已完成' : late ? '已過期' : '未完成'}</span>
              <span className="its-assigned-name">
                <b>{a.title || (ex ? ex.title : `${sec!.code} ${sec!.title}`)}</b>
                <span className="muted small">{ex ? ` ・ 模擬試題 ${ex.code}` : ` ・ 小節 ${sec!.code}`}{a.due_at ? ` ・ 截止 ${fmtDate(a.due_at)}` : ''}</span>
              </span>
              {res && <span className="small">最佳 <b>{res.best.score}/{res.best.total}</b></span>}
              <Link className={`btn small ${res ? '' : 'primary'}`} to={ex ? `/its/m/${ex.code}` : `/its/s/${sec!.code}`}>{res ? '再做一次' : '開始'}</Link>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
