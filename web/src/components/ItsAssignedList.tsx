import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { fmtDate } from '../lib/format'
import { assignmentResult, type ItsAssignment, type ItsAttempt, type ItsExam, type ItsSection } from '../lib/its'

// 學生：老師指派的 ITS 小節／模擬試題
export default function ItsAssignedList({ attempts, sections, todoOnly = false, onCount }: {
  attempts: ItsAttempt[]; sections: ItsSection[]; todoOnly?: boolean; onCount?: (n: number) => void
}) {
  const { profile } = useAuth()
  const [list, setList] = useState<ItsAssignment[] | null>(null)
  const [exams, setExams] = useState<ItsExam[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    Promise.all([
      supabase.from('its_assignments').select('*').order('created_at', { ascending: false }),
      supabase.from('its_exams').select('*'),
    ]).then(([a, e]) => {
      if (a.error) setError(a.error.message)
      // 同一個小節／試題若出現多筆指派（舊資料），只留最早那一筆，原本的作答進度照樣算
      const rows = (a.data as ItsAssignment[]) ?? []
      const earliest = new Map<string, ItsAssignment>()
      for (const x of rows) {
        const k = x.section_id ?? x.exam_id ?? x.id
        const cur = earliest.get(k)
        if (!cur || x.created_at < cur.created_at) earliest.set(k, x)
      }
      setList(rows.filter((x) => earliest.get(x.section_id ?? x.exam_id ?? x.id) === x))
      setExams((e.data as ItsExam[]) ?? [])
    })
  }, [])
  const now = new Date().toISOString()
  const all = (list ?? []).map((a) => {
    const sec = sections.find((s) => s.id === a.section_id)
    const ex = exams.find((x) => x.id === a.exam_id)
    return { a, sec, ex, res: profile ? assignmentResult(a, attempts, profile.id) : null }
  }).filter((r) => r.sec || r.ex)
  const todoCount = all.filter((r) => !r.res).length
  useEffect(() => { if (list) onCount?.(todoCount) }, [list, todoCount, onCount])
  if (error)
    return <section className="card its-assigned"><h3>📌 ITS 觀念題指派</h3><p className="error">讀不到 ITS 指派：{error}。請管理員確認已執行 010_its_assign_exam.sql。</p></section>
  if (!list || !profile) return null
  if (!all.length) return todoOnly ? <section className="card its-assigned"><h3>🎯 ITS 觀念題（未完成）</h3><p className="muted">沒有未完成的 ITS 指派 🎉</p></section> : null
  const rows = todoOnly ? all.filter((r) => !r.res) : all
  const todo = todoCount
  return (
    <section className="card its-assigned">
      <h3>{todoOnly ? 'ITS 觀念題（未完成）' : '📌 老師指派'} <span className="muted small">{todo ? `還有 ${todo} 項沒完成` : '全部完成了！'}</span></h3>
      {todoOnly && !rows.length && <p className="muted">沒有未完成的 ITS 指派 🎉</p>}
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
