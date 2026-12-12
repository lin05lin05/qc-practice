import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type {
  Assignment, AssignmentRecipient, Group, GroupMember, ProgressStatus, Question, ReviewStatus, StudentProfile, Unit,
} from '../lib/types'
import StatusBadge from '../components/StatusBadge'

type Target = 'unit' | 'questions'

interface ProgressLite {
  student_id: string
  question_id: string
  status: ProgressStatus
  review: ReviewStatus
  updated_at: string
}

export default function AssignPage() {
  const { profile } = useAuth()
  const nav = useNavigate()
  const isAdmin = profile?.role === 'admin'
  const [units, setUnits] = useState<Unit[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [assignments, setAssignments] = useState<Assignment[]>([])
  const [recipients, setRecipients] = useState<AssignmentRecipient[]>([])
  const [progress, setProgress] = useState<ProgressLite[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  // 新增指派表單
  const [target, setTarget] = useState<Target>('unit')
  const [unitId, setUnitId] = useState('')
  const [pickedQs, setPickedQs] = useState<Set<string>>(new Set())
  const [pickedGroups, setPickedGroups] = useState<Set<string>>(new Set())
  const [pickedStudents, setPickedStudents] = useState<Set<string>>(new Set())
  const [title, setTitle] = useState('')
  const [due, setDue] = useState('')
  const [busy, setBusy] = useState(false)

  // 進度查看
  const [viewStudent, setViewStudent] = useState('')
  const [viewUnit, setViewUnit] = useState('')

  const load = useCallback(async () => {
    const [u, q, g, m, s, a, r, p] = await Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('assignments').select('*').order('created_at', { ascending: false }),
      supabase.from('assignment_recipients').select('*'),
      supabase.from('question_progress').select('student_id, question_id, status, review, updated_at'),
    ])
    setUnits((u.data as Unit[]) ?? [])
    setQuestions((q.data as Question[]) ?? [])
    setGroups((g.data as Group[]) ?? [])
    setMembers((m.data as GroupMember[]) ?? [])
    setStudents((s.data as StudentProfile[]) ?? [])
    setAssignments((a.data as Assignment[]) ?? [])
    setRecipients((r.data as AssignmentRecipient[]) ?? [])
    setProgress((p.data as ProgressLite[]) ?? [])
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const myGroups = useMemo(() => (isAdmin ? groups : groups.filter((g) => g.teacher_id === profile?.id)), [groups, isAdmin, profile])
  const myGroupIds = useMemo(() => new Set(myGroups.map((g) => g.id)), [myGroups])
  const myStudents = useMemo(
    () => students.filter((s) => isAdmin || s.created_by === profile?.id || members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id))),
    [students, members, myGroupIds, isAdmin, profile],
  )
  const myAssignments = useMemo(() => (isAdmin ? assignments : assignments.filter((a) => a.teacher_id === profile?.id)), [assignments, isAdmin, profile])

  // ── 不准重複指派：算出「選到的學生」已經被指派過哪些題目 ──
  const targetStudents = useMemo(() => {
    const set = new Set(pickedStudents)
    members.forEach((m) => pickedGroups.has(m.group_id) && set.add(m.student_id))
    return set
  }, [pickedStudents, pickedGroups, members])
  const assignedQOf = useMemo(() => {
    const map = new Map<string, Set<string>>()
    for (const sid of targetStudents) {
      const gids = new Set(members.filter((m) => m.student_id === sid).map((m) => m.group_id))
      const qs = new Set<string>()
      for (const a of assignments) {
        if (!recipients.some((r) => r.assignment_id === a.id && (r.student_id === sid || (r.group_id && gids.has(r.group_id))))) continue
        if (a.question_id) qs.add(a.question_id)
        else questions.forEach((q) => q.unit_id === a.unit_id && qs.add(q.id))
      }
      map.set(sid, qs)
    }
    return map
  }, [targetStudents, members, assignments, recipients, questions])
  const hasTarget = targetStudents.size > 0 || pickedGroups.size > 0
  // 每位選到的學生都已經有這題 → 不能再指派（班級還沒有學生時，看這個班級本身有沒有指派過）
  const groupHas = useCallback((qid: string) => [...pickedGroups].every((gid) => assignments.some((a) =>
    recipients.some((r) => r.assignment_id === a.id && r.group_id === gid) &&
    (a.question_id === qid || (a.unit_id && questions.some((q) => q.id === qid && q.unit_id === a.unit_id))))), [pickedGroups, assignments, recipients, questions])
  const coveredQ = useCallback((qid: string) => {
    if (!hasTarget) return false
    const studentsCovered = [...targetStudents].every((sid) => assignedQOf.get(sid)?.has(qid))
    return studentsCovered && (pickedGroups.size === 0 || targetStudents.size > 0 || groupHas(qid))
  }, [hasTarget, targetStudents, assignedQOf, pickedGroups, groupHas])
  const partialQ = (qid: string) => [...targetStudents].filter((sid) => assignedQOf.get(sid)?.has(qid)).length
  const qsOfUnit = (uid: string) => questions.filter((q) => q.unit_id === uid)
  const unitCovered = (uid: string) => {
    const qs = qsOfUnit(uid)
    return qs.length > 0 && qs.every((q) => coveredQ(q.id))
  }
  const openUnits = units.filter((u) => target === 'unit' ? !unitCovered(u.id) : qsOfUnit(u.id).some((q) => !coveredQ(q.id)))
  const hiddenUnits = units.length - openUnits.length
  const unitQs = questions.filter((q) => q.unit_id === unitId && !coveredQ(q.id))
  const partialNote = (() => {
    if (!unitId || !targetStudents.size) return 0
    const qs = target === 'unit' ? qsOfUnit(unitId) : questions.filter((q) => pickedQs.has(q.id))
    return [...targetStudents].filter((sid) => qs.some((q) => assignedQOf.get(sid)?.has(q.id))).length
  })()

  // 換了指派對象後，已經變成「重複」的選擇要自動取消
  useEffect(() => {
    if (unitId && !openUnits.some((u) => u.id === unitId)) setUnitId('')
    if ([...pickedQs].some((id) => coveredQ(id))) setPickedQs(new Set([...pickedQs].filter((id) => !coveredQ(id))))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [targetStudents, pickedGroups, target, assignments, recipients])

  const toggle = (set: Set<string>, id: string, setter: (s: Set<string>) => void) => {
    const next = new Set(set)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setter(next)
  }

  const create = async () => {
    setMsg(null)
    if (!unitId) return setMsg({ ok: false, text: '請先選擇單元' })
    if (target === 'questions' && !pickedQs.size) return setMsg({ ok: false, text: '請至少勾選一題' })
    if (!pickedGroups.size && !pickedStudents.size) return setMsg({ ok: false, text: '請選擇要指派給哪些班級或學生' })
    if (target === 'unit' ? unitCovered(unitId) : [...pickedQs].some((id) => coveredQ(id)))
      return setMsg({ ok: false, text: '選到的對象已經指派過這些題目了，不能重複指派' })
    setBusy(true)
    const base = { teacher_id: profile!.id, title: title.trim() || null, due_at: due ? new Date(due).toISOString() : null }
    const rows: { teacher_id: string; title: string | null; due_at: string | null; unit_id: string | null; question_id: string | null }[] =
      target === 'unit'
        ? [{ ...base, unit_id: unitId, question_id: null }]
        : [...pickedQs].map((qid) => ({ ...base, unit_id: null, question_id: qid }))
    const { data, error } = await supabase.from('assignments').insert(rows).select('id')
    if (error || !data) {
      setBusy(false)
      return setMsg({ ok: false, text: errText(error) })
    }
    const recs = data.flatMap((a) => [
      ...[...pickedGroups].map((gid) => ({ assignment_id: a.id, group_id: gid })),
      ...[...pickedStudents].map((sid) => ({ assignment_id: a.id, student_id: sid })),
    ])
    const { error: e2 } = await supabase.from('assignment_recipients').insert(recs)
    setBusy(false)
    if (e2) {
      // 對象寫入失敗（例如重複指派）就把剛建立的指派一起取消
      await supabase.from('assignments').delete().in('id', data.map((a) => a.id))
      load()
      return setMsg({ ok: false, text: errText(e2) })
    }
    setMsg({ ok: true, text: `指派完成（${rows.length} 項）` })
    setPickedQs(new Set())
    setPickedGroups(new Set())
    setPickedStudents(new Set())
    setTitle('')
    setDue('')
    load()
  }

  const remove = async (a: Assignment) => {
    if (!confirm('確定刪除這個指派？學生的提交紀錄會保留。')) return
    const { error } = await supabase.from('assignments').delete().eq('id', a.id)
    setMsg(error ? { ok: false, text: errText(error) } : { ok: true, text: '已刪除指派' })
    load()
  }

  // ── 進度查看：某位學生被指派了哪些題目（依單元分組） ──
  const assignedFor = useCallback(
    (sid: string) => {
      const groupIds = new Set(members.filter((m) => m.student_id === sid).map((m) => m.group_id))
      const mine = myAssignments.filter((a) =>
        recipients.some((r) => r.assignment_id === a.id && (r.student_id === sid || (r.group_id && groupIds.has(r.group_id)))),
      )
      const qids = new Set<string>()
      const dueByQ = new Map<string, string>()
      for (const a of mine) {
        const qs = a.unit_id ? questions.filter((q) => q.unit_id === a.unit_id) : questions.filter((q) => q.id === a.question_id)
        for (const q of qs) {
          qids.add(q.id)
          if (a.due_at && (!dueByQ.has(q.id) || a.due_at < dueByQ.get(q.id)!)) dueByQ.set(q.id, a.due_at)
        }
      }
      return { qids, dueByQ }
    },
    [members, myAssignments, recipients, questions],
  )

  const view = useMemo(() => {
    if (!viewStudent) return null
    const { qids, dueByQ } = assignedFor(viewStudent)
    const progOf = (qid: string) => progress.find((x) => x.student_id === viewStudent && x.question_id === qid)
    const statusOf = (qid: string): ProgressStatus => {
      const p = progOf(qid)
      return p ? (p.status === 'io_passed' ? 'completed' : p.status) : 'not_started'
    }
    return units
      .filter((u) => !viewUnit || u.id === viewUnit)
      .map((u) => ({
        unit: u,
        qs: questions.filter((q) => q.unit_id === u.id && qids.has(q.id)).map((q) => ({
          q, status: statusOf(q.id), review: progOf(q.id)?.review ?? ('unreviewed' as ReviewStatus), due: dueByQ.get(q.id) ?? null,
        })),
      }))
      .filter((x) => x.qs.length > 0)
  }, [viewStudent, viewUnit, assignedFor, progress, units, questions])

  const targetLabel = (a: Assignment) => {
    if (a.unit_id) {
      const u = units.find((x) => x.id === a.unit_id)
      return u ? `${u.code} ${u.title}` : '（單元已刪除）'
    }
    const q = questions.find((x) => x.id === a.question_id)
    return q ? `${q.code} ${q.title}` : '（題目已刪除）'
  }
  const recipientLabel = (a: Assignment) =>
    recipients
      .filter((r) => r.assignment_id === a.id)
      .map((r) => r.group_id
        ? `👥 ${groups.find((g) => g.id === r.group_id)?.name ?? '（班級已刪除）'}`
        : students.find((s) => s.id === r.student_id)?.display_name ?? '（學生已刪除）')
      .join('、')

  return (
    <div className="page">
      <h2>📮 指派題目</h2>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}

      <section className="card assign-form">
        <h3>新增指派</h3>
        <div className="form-row">
          <label className="field-label">1. 指派對象</label>
          <div>
            {!myGroups.length && !myStudents.length && <p className="muted">還沒有班級或學生，請先到「班級與學生帳號」建立班級。</p>}
            {myGroups.length > 0 && (
              <div className="check-grid">
                {myGroups.map((g) => (
                  <label key={g.id} className="check">
                    <input type="checkbox" checked={pickedGroups.has(g.id)} onChange={() => toggle(pickedGroups, g.id, setPickedGroups)} />
                    👥 {g.name}（{members.filter((m) => m.group_id === g.id).length} 人）
                  </label>
                ))}
              </div>
            )}
            {myStudents.length > 0 && (
              <details>
                <summary className="muted">或個別選擇學生（{pickedStudents.size} 位已選）</summary>
                <div className="check-grid">
                  {myStudents.map((s) => (
                    <label key={s.id} className="check">
                      <input type="checkbox" checked={pickedStudents.has(s.id)} onChange={() => toggle(pickedStudents, s.id, setPickedStudents)} />
                      {s.display_name} <span className="muted">{s.username}</span>
                    </label>
                  ))}
                </div>
              </details>
            )}
          </div>
        </div>

        <div className="form-row">
          <label className="field-label">2. 指派內容</label>
          <div>
            <label className="radio"><input type="radio" checked={target === 'unit'} onChange={() => setTarget('unit')} /> 整個單元</label>
            <label className="radio"><input type="radio" checked={target === 'questions'} onChange={() => setTarget('questions')} /> 指定題目</label>
            <select value={unitId} onChange={(e) => { setUnitId(e.target.value); setPickedQs(new Set()) }}>
              <option value="">選擇單元…</option>
              {openUnits.map((u) => <option key={u.id} value={u.id}>{u.code} {u.title}</option>)}
            </select>
            {hasTarget && hiddenUnits > 0 && <p className="muted small assign-dup-note">已經指派給選到對象的{target === 'unit' ? '單元' : '題目'}不會列出（{hiddenUnits} 個單元已全部指派過）。</p>}
            {target === 'questions' && unitId && !unitQs.length && <p className="muted small">這個單元的題目都已經指派過了。</p>}
            {partialNote > 0 && <p className="muted small assign-dup-note">其中 {partialNote} 位學生已經被指派過部分題目，他們原本的進度不會改變。</p>}
            {target === 'questions' && unitId && (
              <div className="check-grid">
                {unitQs.map((q) => (
                  <label key={q.id} className="check">
                    <input type="checkbox" checked={pickedQs.has(q.id)} onChange={() => toggle(pickedQs, q.id, setPickedQs)} />
                    <code>{q.code}</code> {q.title}
                    {partialQ(q.id) > 0 && <span className="muted small">（{partialQ(q.id)} 位已指派過）</span>}
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="form-row">
          <label className="field-label">3. 其他（選填）</label>
          <div className="inline-form">
            <input placeholder="指派名稱，例：第一週作業" value={title} onChange={(e) => setTitle(e.target.value)} />
            <label className="muted">截止時間 <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
          </div>
        </div>
        <button className="btn primary" onClick={create} disabled={busy}>{busy ? '指派中…' : '確認指派'}</button>
      </section>

      {/* ── 學生進度 ── */}
      <section className="card">
        <h3>學生進度</h3>
        <div className="inline-form">
          <select value={viewStudent} onChange={(e) => setViewStudent(e.target.value)}>
            <option value="">選擇學生…</option>
            {myStudents.map((s) => <option key={s.id} value={s.id}>{s.display_name}（{s.username}）</option>)}
          </select>
          <select value={viewUnit} onChange={(e) => setViewUnit(e.target.value)} disabled={!viewStudent}>
            <option value="">全部單元</option>
            {units.map((u) => <option key={u.id} value={u.id}>{u.code} {u.title}</option>)}
          </select>
          <button className="btn small" onClick={load}>重新整理</button>
        </div>
        {!viewStudent && <p className="muted">選擇一位學生，查看他每個單元、每一題的完成狀態；點題目可以看程式碼並批改。</p>}
        {view && !view.length && <p className="muted">{viewUnit ? '這個單元沒有指派給這位學生。' : '這位學生還沒有被指派題目。'}</p>}
        {view?.map(({ unit, qs }) => {
          const done = qs.filter((x) => x.status === 'completed').length
          return (
            <div key={unit.id} className="student-unit">
              <div className="student-unit-head">
                <span className="unit-code">{unit.code}</span>
                <strong>{unit.title}</strong>
                <span className="bar"><span className="bar-fill" style={{ width: `${(done / qs.length) * 100}%` }} /></span>
                <span className="muted small">{done} / {qs.length}</span>
              </div>
              <table className="data-table">
                <tbody>
                  {qs.map(({ q, status, review, due }) => (
                    <tr
                      key={q.id}
                      className={status !== 'not_started' ? 'clickable' : ''}
                      title={status !== 'not_started' ? '點一下查看程式碼並批改' : ''}
                      onClick={() => status !== 'not_started' && nav(`/review/${viewStudent}/${q.code}`)}
                    >
                      <td className="w-code"><code>{q.code}</code></td>
                      <td>{q.title}</td>
                      <td className="muted small">{due && status !== 'completed' ? <span className={isOverdue(due) ? 'bad-text' : ''}>截止 {fmtDate(due)}</span> : ''}</td>
                      <td className="right"><StatusBadge status={status} review={review} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )
        })}
      </section>

      {/* ── 指派紀錄（收合，供刪除） ── */}
      <details className="card history">
        <summary><strong>指派紀錄</strong> <span className="muted small">（{myAssignments.length} 筆，可在這裡刪除）</span></summary>
        {!myAssignments.length && <p className="muted">還沒有指派。</p>}
        <table className="data-table">
          <tbody>
            {myAssignments.map((a) => (
              <tr key={a.id}>
                <td>
                  <div>{a.title ? <><strong>{a.title}</strong> · </> : null}{targetLabel(a)}</div>
                  <div className="muted small">
                    對象：{recipientLabel(a) || '（無）'} · {fmtDate(a.created_at, false)}
                    {a.due_at && <> · 截止 {fmtDate(a.due_at)}</>}
                  </div>
                </td>
                <td className="right"><button className="link-btn danger small" onClick={() => remove(a)}>刪除</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  )
}
