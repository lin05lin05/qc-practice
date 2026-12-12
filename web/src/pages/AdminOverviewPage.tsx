import { Fragment, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText, fmtDate } from '../lib/format'
import type { Assignment, AssignmentRecipient, Group, GroupMember, Question, StudentProfile, Unit } from '../lib/types'
import { assignedMap, buildStats, CELL_LABEL, pct, type ProgressLite, type SubStat } from '../lib/stats'
import Mascot from '../components/Mascot'

interface Data {
  units: Unit[]; questions: Question[]; groups: Group[]; members: GroupMember[]
  people: StudentProfile[]; assignments: Assignment[]; recipients: AssignmentRecipient[]
  progress: ProgressLite[]; subs: SubStat[]; its: { student_id: string; score: number; total: number }[]
}

interface Summary {
  students: StudentProfile[]
  groups: Group[]
  assignmentCount: number
  assigned: number
  done: number
  pending: number
  stuck: number
  lastActivity: string | null
  units: { unit: Unit; assigned: number; done: number }[]
  studentStats: { student: StudentProfile; assigned: number; completed: number; attempts: number; lastSubmitted: string | null }[]
  cell: (sid: string, qid: string) => string | null
  qs: Question[]
}

// 管理員總覽：全部老師一覽 → 選一位老師看他的班級、完成率與每位學生
export default function AdminOverviewPage() {
  const [data, setData] = useState<Data | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [teacherId, setTeacherId] = useState('')

  useEffect(() => {
    Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').order('username'),
      supabase.from('assignments').select('*'),
      supabase.from('assignment_recipients').select('*'),
      supabase.from('question_progress').select('student_id, question_id, status, review, teacher_comment, completed_at, reviewed_at, updated_at'),
      supabase.rpc('submission_stats'),
      supabase.from('its_attempts').select('student_id, score, total'),
    ]).then((r) => {
      const err = r.find((x) => x.error)?.error
      if (err) setError(errText(err))
      const [u, q, g, m, p, a, rc, pg, st, it] = r
      setData({
        units: (u.data as Unit[]) ?? [], questions: (q.data as Question[]) ?? [], groups: (g.data as Group[]) ?? [],
        members: (m.data as GroupMember[]) ?? [], people: (p.data as StudentProfile[]) ?? [],
        assignments: (a.data as Assignment[]) ?? [], recipients: (rc.data as AssignmentRecipient[]) ?? [],
        progress: (pg.data as ProgressLite[]) ?? [], subs: (st.data as SubStat[]) ?? [],
        its: (it.data as { student_id: string; score: number; total: number }[]) ?? [],
      })
    })
  }, [])

  const teachers = useMemo(() => (data ? data.people.filter((p) => p.role === 'teacher') : []), [data])

  // 計算某位老師（或某個班級）的摘要
  const summarize = useMemo(() => {
    if (!data) return null
    return (tid: string, onlyGroup?: string): Summary => {
      const tGroups = data.groups.filter((g) => g.teacher_id === tid)
      const tGroupIds = new Set(tGroups.map((g) => g.id))
      let students = data.people.filter((p) => p.role === 'student' &&
        (p.created_by === tid || data.members.some((m) => m.student_id === p.id && tGroupIds.has(m.group_id))))
      if (onlyGroup) students = students.filter((s) => data.members.some((m) => m.group_id === onlyGroup && m.student_id === s.id))
      const tAssignments = data.assignments.filter((a) => a.teacher_id === tid)
      const assigned = assignedMap(tAssignments, data.recipients, data.members, data.questions)
      const st = buildStats({ students, questions: data.questions, units: data.units, assigned, progress: data.progress, subs: data.subs })
      const sum = (f: (x: (typeof st.questionStats)[number]) => number) => st.questionStats.reduce((a, x) => a + f(x), 0)
      const pending = data.progress.filter((p) =>
        (p.status === 'completed' || p.status === 'io_passed') && p.review === 'unreviewed' &&
        students.some((s) => s.id === p.student_id) && assigned.get(p.student_id)?.has(p.question_id)).length
      const last = st.studentStats.map((x) => x.lastSubmitted).filter(Boolean).sort().pop() ?? null
      const units = data.units.map((u) => {
        const qs = st.questionStats.filter((x) => x.question.unit_id === u.id)
        return { unit: u, assigned: qs.reduce((a, x) => a + x.assigned, 0), done: qs.reduce((a, x) => a + x.completed, 0) }
      }).filter((x) => x.assigned > 0)
      return {
        students, groups: tGroups, assignmentCount: tAssignments.length,
        assigned: sum((x) => x.assigned), done: sum((x) => x.completed), pending, stuck: sum((x) => x.stuck),
        lastActivity: last, units, studentStats: st.studentStats, cell: st.cell, qs: st.questions,
      }
    }
  }, [data])

  if (error) return <div className="center-msg error">{error}</div>
  if (!data || !summarize) return <div className="center-msg"><Mascot size={80} mood="think" /><p>整理資料中…</p></div>

  const teacher = teachers.find((t) => t.id === teacherId)
  const rows = teachers.map((t) => ({ t, s: summarize(t.id) }))
  const allStudents = data.people.filter((p) => p.role === 'student').length
  const totAssigned = rows.reduce((a, r) => a + r.s.assigned, 0)
  const totDone = rows.reduce((a, r) => a + r.s.done, 0)

  return (
    <div className="page">
      <div className="tasks-head">
        <h2>🏫 總覽</h2>
        <select className="teacher-pick" value={teacherId} onChange={(e) => setTeacherId(e.target.value)}>
          <option value="">全部老師</option>
          {teachers.map((t) => <option key={t.id} value={t.id}>{t.display_name}（{t.username}）</option>)}
        </select>
      </div>

      {!teacher ? (
        <>
          <div className="stat-cards">
            <Stat n={teachers.length} label="位老師" />
            <Stat n={allStudents} label="位學生" />
            <Stat n={data.questions.length} label="題庫題數" />
            <Stat n={pct(totAssigned ? totDone / totAssigned : 0)} label={`整體完成率（${totDone} / ${totAssigned}）`} ok />
          </div>
          <section className="card">
            <h3 style={{ marginTop: 0 }}>各位老師</h3>
            {!teachers.length ? (
              <div className="empty-state"><Mascot size={72} mood="think" /><p className="muted">還沒有老師帳號，到「帳號管理」新增。</p></div>
            ) : (
              <table className="data-table">
                <thead><tr><th>老師</th><th className="num">班級</th><th className="num">學生</th><th className="num">指派</th><th>完成率</th><th className="num">卡住</th><th>學生最後提交</th></tr></thead>
                <tbody>
                  {rows.map(({ t, s }) => (
                    <tr key={t.id} className="clickable" onClick={() => setTeacherId(t.id)} title="點一下看這位老師的班級">
                      <td>{t.display_name} <span className="muted small">{t.username}</span></td>
                      <td className="num">{s.groups.length}</td>
                      <td className="num">{s.students.length}</td>
                      <td className="num">{s.assignmentCount}</td>
                      <td><Bar v={s.assigned ? s.done / s.assigned : 0} /> {s.assigned ? pct(s.done / s.assigned) : '—'}</td>
                      <td className={`num ${s.stuck ? 'bad-text' : 'muted'}`}>{s.stuck}</td>
                      <td className="muted small">{s.lastActivity ? fmtDate(s.lastActivity) : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        </>
      ) : (
        <TeacherSummary data={data} s={summarize(teacher.id)} summarize={summarize} teacherId={teacher.id} name={teacher.display_name} onBack={() => setTeacherId('')} />
      )}
    </div>
  )
}

function TeacherSummary({ data, s, summarize, teacherId, name, onBack }: {
  data: Data; s: Summary; summarize: (tid: string, g?: string) => Summary; teacherId: string; name: string; onBack: () => void
}) {
  const label = (a: Assignment) => {
    if (a.unit_id) {
      const u = data.units.find((x) => x.id === a.unit_id)
      return u ? `${u.code} ${u.title}` : '（單元已刪除）'
    }
    const q = data.questions.find((x) => x.id === a.question_id)
    return q ? `${q.code} ${q.title}` : '（題目已刪除）'
  }
  const assignments = data.assignments.filter((a) => a.teacher_id === teacherId).sort((a, b) => b.created_at.localeCompare(a.created_at))
  const [classId, setClassId] = useState('')
  const [openStu, setOpenStu] = useState<string | null>(null)
  const classOf = (sid: string) => s.groups.filter((g) => data.members.some((m) => m.group_id === g.id && m.student_id === sid)).map((g) => g.name).join('、') || '（不在班級）'
  const shownStudents = s.studentStats
    .filter((x) => !classId || data.members.some((m) => m.group_id === classId && m.student_id === x.student.id))
    .sort((a, b) => a.student.username.localeCompare(b.student.username, undefined, { numeric: true }))
  return (
    <>
      <button className="link-btn back" onClick={onBack}>← 回全部老師</button>
      <h3 className="teacher-title">{name} 的班級</h3>
      <div className="stat-cards six">
        <Stat n={s.groups.length} label="個班級" />
        <Stat n={s.students.length} label="位學生" />
        <Stat n={s.assignmentCount} label="個指派" />
        <Stat n={pct(s.assigned ? s.done / s.assigned : 0)} label={`完成率（${s.done} / ${s.assigned}）`} ok />
        <Stat n={s.stuck} label="人次卡住" />
      </div>

      <div className="review-grid">
        <section className="card">
          <h3 style={{ marginTop: 0 }}>各班級</h3>
          {!s.groups.length ? <p className="muted">還沒有建立班級。</p> : (
            <table className="data-table">
              <thead><tr><th>班級</th><th className="num">學生</th><th>完成率</th></tr></thead>
              <tbody>
                {s.groups.map((g) => {
                  const gs = summarize(teacherId, g.id)
                  return (
                    <tr key={g.id} className={`clickable ${classId === g.id ? 'selected' : ''}`} onClick={() => setClassId(classId === g.id ? '' : g.id)}>
                      <td>👥 {g.name} <span className="link-btn small">看學生 →</span></td>
                      <td className="num">{gs.students.length}</td>
                      <td><Bar v={gs.assigned ? gs.done / gs.assigned : 0} /> {gs.assigned ? pct(gs.done / gs.assigned) : '—'}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          )}
        </section>
        <section className="card">
          <h3 style={{ marginTop: 0 }}>各單元完成率</h3>
          {!s.units.length ? <p className="muted">還沒有指派題目。</p> : (
            <table className="data-table">
              <tbody>
                {s.units.map((u) => (
                  <tr key={u.unit.id}>
                    <td><span className="unit-code">{u.unit.code}</span> {u.unit.title.replace(/^第\d+類：/, '')}</td>
                    <td><Bar v={u.done / u.assigned} /> {pct(u.done / u.assigned)}</td>
                    <td className="num muted small">{u.done}/{u.assigned}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>

      <section className="card" id="admin-students">
        <div className="tasks-head">
          <h3 style={{ margin: 0 }}>學生（{shownStudents.length}）</h3>
          <select value={classId} onChange={(e) => setClassId(e.target.value)}>
            <option value="">全部班級</option>
            {s.groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
          </select>
        </div>
        {!shownStudents.length ? <p className="muted">沒有學生。</p> : (
          <table className="data-table">
            <thead><tr><th>帳號</th><th>姓名</th><th>班級</th><th>TQC 完成</th><th className="num">提交次數</th><th>最後提交</th><th>ITS</th><th></th></tr></thead>
            <tbody>
              {shownStudents.map((x) => {
                const its = data.its.filter((a) => a.student_id === x.student.id)
                const itsRate = its.length ? its.reduce((t, a) => t + a.score / a.total, 0) / its.length : null
                const isOpen = openStu === x.student.id
                return (
                  <Fragment key={x.student.id}>
                    <tr className="clickable" onClick={() => setOpenStu(isOpen ? null : x.student.id)}>
                      <td><code>{x.student.username}</code></td>
                      <td>{x.student.display_name}</td>
                      <td className="muted small">{classOf(x.student.id)}</td>
                      <td><Bar v={x.assigned ? x.completed / x.assigned : 0} /> {x.completed}/{x.assigned}</td>
                      <td className="num">{x.attempts}</td>
                      <td className="muted small">{x.lastSubmitted ? fmtDate(x.lastSubmitted) : '—'}</td>
                      <td className="small">{its.length ? `${its.length} 次・平均 ${pct(itsRate!)}` : '—'}</td>
                      <td className="right"><span className="link-btn small">{isOpen ? '收起' : '各題 ▸'}</span></td>
                    </tr>
                    {isOpen && (
                      <tr className="sub-row">
                        <td colSpan={8}>
                          <div className="q-chips">
                            {s.qs.filter((q) => s.cell(x.student.id, q.id) !== null).map((q) => {
                              const c = s.cell(x.student.id, q.id)!
                              return (
                                <Link key={q.id} className={`q-chip cell-${c}`} to={`/review/${x.student.id}/${q.code}`} title={CELL_LABEL[c as keyof typeof CELL_LABEL]}>
                                  {q.code} {CELL_LABEL[c as keyof typeof CELL_LABEL]}
                                </Link>
                              )
                            })}
                            {!s.qs.some((q) => s.cell(x.student.id, q.id) !== null) && <span className="muted small">還沒有被指派 TQC 題目</span>}
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                )
              })}
            </tbody>
          </table>
        )}
        <p className="muted small">點學生可以看他每一題的狀態，再點題號可以看他最新繳交的程式碼。</p>
      </section>

      <details className="card history">
        <summary><strong>指派紀錄</strong> <span className="muted small">（{assignments.length} 筆）</span></summary>
        <table className="data-table">
          <tbody>
            {assignments.map((a) => (
              <tr key={a.id}>
                <td>{a.title ? <><strong>{a.title}</strong> · </> : null}{label(a)}</td>
                <td className="muted small right">{fmtDate(a.created_at, false)}{a.due_at && ` · 截止 ${fmtDate(a.due_at)}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>

    </>
  )
}

function Stat({ n, label, ok }: { n: number | string; label: string; ok?: boolean }) {
  return (
    <div className="card stat">
      <div className={`stat-num ${ok ? 'ok-text' : ''}`}>{n}</div>
      <div className="muted small">{label}</div>
    </div>
  )
}

function Bar({ v }: { v: number }) {
  return <span className="bar"><span className="bar-fill" style={{ width: `${Math.round(v * 100)}%` }} /></span>
}
