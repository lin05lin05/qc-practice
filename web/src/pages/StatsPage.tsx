import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Assignment, AssignmentRecipient, Group, GroupMember, Question, StudentProfile, Unit } from '../lib/types'
import { assignedMap, buildStats, CELL_LABEL, pct, type CellState, type ProgressLite, type SubStat } from '../lib/stats'
import { exportWorkbook } from '../lib/exportExcel'

// 統計：各題完成率、最多人卡住的題目、每位學生進度，並可匯出 Excel
export default function StatsPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const nav = useNavigate()
  const [data, setData] = useState<{
    units: Unit[]; questions: Question[]; groups: Group[]; members: GroupMember[]; students: StudentProfile[]
    assignments: Assignment[]; recipients: AssignmentRecipient[]; progress: ProgressLite[]; subs: SubStat[]
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [groupId, setGroupId] = useState('')
  const [unitId, setUnitId] = useState('')
  const [studentId, setStudentId] = useState('')
  const [sortBy, setSortBy] = useState<'code' | 'stuck' | 'rate'>('code')
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('assignments').select('*'),
      supabase.from('assignment_recipients').select('*'),
      supabase.from('question_progress').select('student_id, question_id, status, review, teacher_comment, completed_at, reviewed_at, updated_at'),
      supabase.rpc('submission_stats'),
    ]).then((r) => {
      const err = r.find((x) => x.error)?.error
      if (err) setError(errText(err))
      const [u, q, g, m, s, a, rc, p, st] = r
      setData({
        units: (u.data as Unit[]) ?? [], questions: (q.data as Question[]) ?? [], groups: (g.data as Group[]) ?? [],
        members: (m.data as GroupMember[]) ?? [], students: (s.data as StudentProfile[]) ?? [],
        assignments: (a.data as Assignment[]) ?? [], recipients: (rc.data as AssignmentRecipient[]) ?? [],
        progress: (p.data as ProgressLite[]) ?? [], subs: (st.data as SubStat[]) ?? [],
      })
    })
  }, [])

  const myGroups = useMemo(() => (data ? data.groups.filter((g) => isAdmin || g.teacher_id === profile?.id) : []), [data, isAdmin, profile])

  const computed = useMemo(() => {
    if (!data) return null
    const myGroupIds = new Set(myGroups.map((g) => g.id))
    let students = data.students.filter((s) => isAdmin || s.created_by === profile?.id || data.members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id)))
    if (groupId) students = students.filter((s) => data.members.some((m) => m.group_id === groupId && m.student_id === s.id))
    const studentOptions = students
    if (studentId) students = students.filter((s) => s.id === studentId)
    const myAssignments = data.assignments.filter((a) => isAdmin || a.teacher_id === profile?.id)
    const assigned = assignedMap(myAssignments, data.recipients, data.members, data.questions)
    // 依單元順序、再依題目順序排列（Excel 欄位也照這個順序）
    const unitOrder = new Map(data.units.map((u) => [u.id, u.sort_order]))
    const ordered = [...data.questions].sort((a, b) => (unitOrder.get(a.unit_id) ?? 0) - (unitOrder.get(b.unit_id) ?? 0) || a.sort_order - b.sort_order)
    const questions = unitId ? ordered.filter((q) => q.unit_id === unitId) : ordered
    return { students, studentOptions, ...buildStats({ students, questions, units: data.units, assigned, progress: data.progress, subs: data.subs }) }
  }, [data, myGroups, groupId, unitId, studentId, isAdmin, profile])

  if (error) return <div className="center-msg error">{error}</div>
  if (!data || !computed) return <div className="center-msg">計算中…</div>

  const { students, studentOptions, questions, questionStats, studentStats, cell, subKey, progKey } = computed

  // 卡住清單：每一組「學生 × 題目」中，已開始但未完成（進行中、需修改）
  const stuckPairs: { sid: string; name: string; username: string; qcode: string; qtitle: string; state: CellState; attempts: number; last: string | null }[] = []
  for (const st of students) {
    for (const q of questions) {
      const c = cell(st.id, q.id)
      if (c !== 'in_progress' && c !== 'needs_revision') continue
      const sub = subKey.get(`${st.id}|${q.id}`)
      stuckPairs.push({
        sid: st.id, name: st.display_name, username: st.username, qcode: q.code, qtitle: q.title, state: c,
        attempts: sub?.attempts ?? 0, last: sub?.last_submitted ?? progKey.get(`${st.id}|${q.id}`)?.updated_at ?? null,
      })
    }
  }
  stuckPairs.sort((a, b) => b.attempts - a.attempts || a.name.localeCompare(b.name))
  const oneStudent = studentId ? students[0] : null
  const totalAssigned = questionStats.reduce((a, x) => a + x.assigned, 0)
  const totalDone = questionStats.reduce((a, x) => a + x.completed, 0)
  const pending = data.progress.filter((p) =>
    (p.status === 'completed' || p.status === 'io_passed') && p.review === 'unreviewed' &&
    students.some((s) => s.id === p.student_id) && questions.some((q) => q.id === p.question_id)).length
  const stuckTop = [...questionStats].filter((x) => x.stuck > 0)
    .sort((a, b) => b.stuck - a.stuck || a.completionRate - b.completionRate).slice(0, 5)
  const sorted = [...questionStats].sort((a, b) =>
    sortBy === 'stuck' ? b.stuck - a.stuck || a.completionRate - b.completionRate
      : sortBy === 'rate' ? a.completionRate - b.completionRate || b.stuck - a.stuck
        : questions.indexOf(a.question) - questions.indexOf(b.question))

  const scopeLabel = [
    studentId ? students[0]?.display_name : groupId ? myGroups.find((g) => g.id === groupId)?.name : '全部學生',
    unitId ? data.units.find((u) => u.id === unitId)?.code : null,
  ].filter(Boolean).join('_')

  const doExport = async () => {
    setExporting(true)
    try {
      await exportWorkbook({ scopeLabel, units: data.units, ...computed })
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="page">
      <div className="tasks-head">
        <h2>TQC 進度統計</h2>
        <button className="btn primary" onClick={doExport} disabled={exporting || !questions.length}>
          {exporting ? '產生中…' : '⬇ 匯出 Excel'}
        </button>
      </div>
      <div className="inline-form">
        <select value={groupId} onChange={(e) => { setGroupId(e.target.value); setStudentId('') }}>
          <option value="">全部群組</option>
          {myGroups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
        <select value={studentId} onChange={(e) => setStudentId(e.target.value)}>
          <option value="">全部學生</option>
          {studentOptions.map((st) => <option key={st.id} value={st.id}>{st.display_name}（{st.username}）</option>)}
        </select>
        <select value={unitId} onChange={(e) => setUnitId(e.target.value)}>
          <option value="">全部單元</option>
          {data.units.map((u) => <option key={u.id} value={u.id}>{u.code} {u.title}</option>)}
        </select>
      </div>

      {!questions.length ? (
        <div className="card muted">這個範圍內還沒有指派任何題目。</div>
      ) : (
        <>
          <div className="stat-cards">
            <div className="card stat"><div className="stat-num">{students.length}</div><div className="muted small">位學生</div></div>
            <div className="card stat"><div className="stat-num">{questions.length}</div><div className="muted small">題有指派</div></div>
            <div className="card stat"><div className="stat-num ok-text">{pct(totalAssigned ? totalDone / totalAssigned : 0)}</div><div className="muted small">整體完成率（{totalDone} / {totalAssigned}）</div></div>
            <div className="card stat clickable-card" onClick={() => nav('/stats?tab=review')}><div className="stat-num">{pending}</div><div className="muted small">題待批改 →</div></div>
          </div>

          {oneStudent && (
            <section className="card">
              <h3 style={{ marginTop: 0 }}>🧸 {oneStudent.display_name} 的各題狀況</h3>
              <table className="data-table">
                <thead><tr><th>題目</th><th>狀態</th><th className="num">提交次數</th><th>最後提交</th><th></th></tr></thead>
                <tbody>
                  {questions.filter((q) => cell(oneStudent.id, q.id) !== null).map((q) => {
                    const c = cell(oneStudent.id, q.id)!
                    const sub = subKey.get(`${oneStudent.id}|${q.id}`)
                    return (
                      <tr key={q.id} className={c !== 'not_started' ? 'clickable' : ''} onClick={() => c !== 'not_started' && nav(`/review/${oneStudent.id}/${q.code}`)}>
                        <td><code>{q.code}</code> {q.title}</td>
                        <td><span className={`status cell-${c}`}>{CELL_LABEL[c]}</span></td>
                        <td className="num">{sub?.attempts ?? 0}</td>
                        <td className="muted small">{sub ? fmtDate(sub.last_submitted) : ''}</td>
                        <td className="right">{c !== 'not_started' && <span className="link-btn">看最新程式碼 →</span>}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </section>
          )}

          <section className="card">
            <h3 style={{ marginTop: 0 }}>🐢 誰卡在哪一題（{stuckPairs.length}）</h3>
            <p className="muted small">已經開始作答但還沒完成，或被退回需修改的題目。提交次數多的排前面，點一列可以看程式碼。</p>
            {!stuckPairs.length && <p className="muted">目前沒有人卡住 🎉</p>}
            {stuckPairs.length > 0 && (
              <table className="data-table">
                <thead><tr><th>學生</th><th>題目</th><th>狀態</th><th className="num">提交次數</th><th>最後活動</th></tr></thead>
                <tbody>
                  {stuckPairs.map((x) => (
                    <tr key={`${x.sid}-${x.qcode}`} className="clickable" onClick={() => nav(`/review/${x.sid}/${x.qcode}`)}>
                      <td>{x.name} <span className="muted small">{x.username}</span></td>
                      <td><code>{x.qcode}</code> {x.qtitle}</td>
                      <td><span className={`status cell-${x.state}`}>{CELL_LABEL[x.state]}</span></td>
                      <td className="num">{x.attempts}</td>
                      <td className="muted small">{x.last ? fmtDate(x.last) : ''}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          {!oneStudent && stuckTop.length > 0 && (
            <section className="card">
              <h3 style={{ marginTop: 0 }}>最多人卡住的題目</h3>
              <p className="muted small">卡住＝已經開始作答（存過草稿或提交過）但還沒完成。</p>
              <ol className="stuck-list">
                {stuckTop.map((x) => (
                  <li key={x.question.id}>
                    <code>{x.question.code}</code> {x.question.title}
                    <span className="bad-text"> · {x.stuck} 人卡住</span>
                    <span className="muted small"> · 完成率 {pct(x.completionRate)}{x.avgAttempts !== null && ` · 平均提交 ${x.avgAttempts.toFixed(1)} 次`}</span>
                  </li>
                ))}
              </ol>
            </section>
          )}

          <section className="card">
            <div className="tasks-head">
              <h3 style={{ margin: 0 }}>各題統計</h3>
              <div className="seg">
                <button className={sortBy === 'code' ? 'on' : ''} onClick={() => setSortBy('code')}>依題號</button>
                <button className={sortBy === 'stuck' ? 'on' : ''} onClick={() => setSortBy('stuck')}>卡住人數</button>
                <button className={sortBy === 'rate' ? 'on' : ''} onClick={() => setSortBy('rate')}>完成率低→高</button>
              </div>
            </div>
            <table className="data-table stats-table">
              <thead>
                <tr><th>題目</th><th>完成率</th><th className="num">已完成</th><th className="num">卡住</th><th className="num">未開始</th><th className="num">需修改</th><th className="num">平均提交</th><th className="num">一次就過</th></tr>
              </thead>
              <tbody>
                {sorted.map((x) => (
                  <tr key={x.question.id}>
                    <td><code>{x.question.code}</code> {x.question.title}</td>
                    <td>
                      <span className="bar"><span className="bar-fill" style={{ width: `${x.completionRate * 100}%` }} /></span>
                      {pct(x.completionRate)}
                    </td>
                    <td className="num">{x.completed}/{x.assigned}</td>
                    <td className={`num ${x.stuck ? 'bad-text' : 'muted'}`}>{x.stuck}</td>
                    <td className="num muted">{x.notStarted}</td>
                    <td className="num">{x.needsRevision || ''}</td>
                    <td className="num">{x.avgAttempts === null ? '—' : x.avgAttempts.toFixed(1)}</td>
                    <td className="num">{pct(x.firstTryRate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {!oneStudent && <section className="card">
            <h3 style={{ marginTop: 0 }}>學生進度 <span className="muted small">點學生可以看他每一題的紀錄與最新程式碼</span></h3>
            <table className="data-table">
              <thead>
                <tr><th>學生</th><th>完成率</th><th className="num">已完成</th><th className="num">需修改</th><th className="num">提交次數</th><th>最後提交</th></tr>
              </thead>
              <tbody>
                {[...studentStats].sort((a, b) => a.completionRate - b.completionRate).map((x) => (
                  <tr key={x.student.id} className="clickable" onClick={() => { setStudentId(x.student.id); window.scrollTo({ top: 0, behavior: 'smooth' }) }}>
                    <td>{x.student.display_name} <span className="muted small">{x.student.username}</span> <span className="link-btn small">看紀錄 →</span></td>
                    <td>
                      <span className="bar"><span className="bar-fill" style={{ width: `${x.completionRate * 100}%` }} /></span>
                      {x.assigned ? pct(x.completionRate) : '—'}
                    </td>
                    <td className="num">{x.completed}/{x.assigned}</td>
                    <td className="num">{x.needsRevision || ''}</td>
                    <td className="num">{x.attempts}</td>
                    <td className="muted small">{x.lastSubmitted ? fmtDate(x.lastSubmitted) : '尚未提交'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>}
        </>
      )}
    </div>
  )
}
