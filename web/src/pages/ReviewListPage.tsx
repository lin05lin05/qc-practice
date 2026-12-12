import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { fmtDate } from '../lib/format'
import type { Group, GroupMember, Question, QuestionProgress, StudentProfile } from '../lib/types'
import StatusBadge from '../components/StatusBadge'
import Mascot from '../components/Mascot'

type Filter = 'pending' | 'needs_revision' | 'approved'

// 批改清單：已完成但還沒批改的題目（也可切換看需修改、已通過）
export default function ReviewListPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const nav = useNavigate()
  const [rows, setRows] = useState<QuestionProgress[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [filter, setFilter] = useState<Filter>('pending')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      supabase.from('question_progress').select('*').neq('status', 'not_started').order('updated_at', { ascending: false }),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order'),
      supabase.from('groups').select('*'),
      supabase.from('group_members').select('group_id, student_id'),
    ]).then(([p, s, q, g, m]) => {
      setRows((p.data as QuestionProgress[]) ?? [])
      setStudents((s.data as StudentProfile[]) ?? [])
      setQuestions((q.data as Question[]) ?? [])
      setGroups((g.data as Group[]) ?? [])
      setMembers((m.data as GroupMember[]) ?? [])
      setLoading(false)
    })
  }, [])

  const myStudentIds = useMemo(() => {
    const myGroupIds = new Set(groups.filter((g) => isAdmin || g.teacher_id === profile?.id).map((g) => g.id))
    return new Set(students
      .filter((s) => isAdmin || s.created_by === profile?.id || members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id)))
      .map((s) => s.id))
  }, [students, groups, members, isAdmin, profile])

  const mine = rows.filter((r) => myStudentIds.has(r.student_id))
  const lists: Record<Filter, QuestionProgress[]> = {
    pending: mine.filter((r) => (r.status === 'completed' || r.status === 'io_passed') && r.review === 'unreviewed'),
    needs_revision: mine.filter((r) => r.review === 'needs_revision'),
    approved: mine.filter((r) => r.review === 'approved'),
  }
  const shown = lists[filter]

  if (loading) return <div className="center-msg">載入中…</div>

  return (
    <div className="page narrow">
      <div className="tasks-head">
        <h2>✏️ 批改</h2>
        <div className="seg">
          <button className={filter === 'pending' ? 'on' : ''} onClick={() => setFilter('pending')}>待批改（{lists.pending.length}）</button>
          <button className={filter === 'needs_revision' ? 'on' : ''} onClick={() => setFilter('needs_revision')}>需修改（{lists.needs_revision.length}）</button>
          <button className={filter === 'approved' ? 'on' : ''} onClick={() => setFilter('approved')}>已通過（{lists.approved.length}）</button>
        </div>
      </div>
      <section className="card">
        {!shown.length && (
          <div className="empty-state">
            <Mascot size={72} mood="happy" />
            <p className="muted">{filter === 'pending' ? '目前沒有待批改的題目。學生提交並通過全部測資後，會出現在這裡。' : '沒有資料。'}</p>
          </div>
        )}
        {shown.length > 0 && (
          <table className="data-table">
            <thead>
              <tr><th>學生</th><th>題目</th><th>{filter === 'pending' ? '完成時間' : '批改時間'}</th><th></th></tr>
            </thead>
            <tbody>
              {shown.map((r) => {
                const s = students.find((x) => x.id === r.student_id)
                const q = questions.find((x) => x.id === r.question_id)
                if (!s || !q) return null
                return (
                  <tr key={`${r.student_id}-${r.question_id}`} className="clickable" onClick={() => nav(`/review/${s.id}/${q.code}`)}>
                    <td>{s.display_name} <span className="muted small">{s.username}</span></td>
                    <td><code>{q.code}</code> {q.title}</td>
                    <td className="muted small">{fmtDate(filter === 'pending' ? r.completed_at ?? r.updated_at : r.reviewed_at)}</td>
                    <td className="right"><StatusBadge status={r.status} review={r.review} /></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
