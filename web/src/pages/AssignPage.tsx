import { useCallback, useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type {
  Assignment, AssignmentRecipient, Group, GroupMember, ProgressRow, Question, StudentProfile, Unit,
} from '../lib/types'

// 指派：選單元（可再挑題）→ 選學生（群組可一鍵全選）→ 確認
export default function AssignPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const [units, setUnits] = useState<Unit[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [assignments, setAssignments] = useState<Assignment[]>([])
  const [recipients, setRecipients] = useState<AssignmentRecipient[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  // 表單：unitId -> 勾選的題目 id（空集合以外 = 只指派部分題目）
  const [pickedUnits, setPickedUnits] = useState<Set<string>>(new Set())
  const [pickedQs, setPickedQs] = useState<Record<string, Set<string>>>({})
  const [expandUnit, setExpandUnit] = useState<string | null>(null)
  const [pickedStudents, setPickedStudents] = useState<Set<string>>(new Set())
  const [due, setDue] = useState('')
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => {
    const [u, q, g, m, s, a, r] = await Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('assignments').select('*').order('created_at', { ascending: false }),
      supabase.from('assignment_recipients').select('*'),
    ])
    setUnits((u.data as Unit[]) ?? [])
    setQuestions((q.data as Question[]) ?? [])
    setGroups((g.data as Group[]) ?? [])
    setMembers((m.data as GroupMember[]) ?? [])
    setStudents((s.data as StudentProfile[]) ?? [])
    setAssignments((a.data as Assignment[]) ?? [])
    setRecipients((r.data as AssignmentRecipient[]) ?? [])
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

  const toggleSet = (set: Set<string>, id: string) => {
    const next = new Set(set)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    return next
  }
  const toggleUnit = (id: string) => {
    setPickedUnits(toggleSet(pickedUnits, id))
    if (pickedUnits.has(id) && expandUnit === id) setExpandUnit(null)
  }
  const toggleQ = (uid: string, qid: string) => {
    const unitQs = questions.filter((q) => q.unit_id === uid).map((q) => q.id)
    const cur = pickedQs[uid] ?? new Set(unitQs) // 預設整個單元全選
    setPickedQs({ ...pickedQs, [uid]: toggleSet(cur, qid) })
  }
  const selectGroup = (gid: string) => {
    const ids = members.filter((m) => m.group_id === gid).map((m) => m.student_id)
    const allIn = ids.every((id) => pickedStudents.has(id))
    const next = new Set(pickedStudents)
    ids.forEach((id) => (allIn ? next.delete(id) : next.add(id)))
    setPickedStudents(next)
  }

  const create = async () => {
    setMsg(null)
    if (!pickedUnits.size) return setMsg({ ok: false, text: '請選擇至少一個單元' })
    if (!pickedStudents.size) return setMsg({ ok: false, text: '請選擇至少一位學生' })
    setBusy(true)
    const base = { teacher_id: profile!.id, title: null, due_at: due ? new Date(due).toISOString() : null }
    const rows: { teacher_id: string; title: null; due_at: string | null; unit_id: string | null; question_id: string | null }[] = []
    for (const uid of pickedUnits) {
      const unitQs = questions.filter((q) => q.unit_id === uid)
      const sel = pickedQs[uid]
      if (!sel || sel.size === unitQs.length) rows.push({ ...base, unit_id: uid, question_id: null })
      else unitQs.filter((q) => sel.has(q.id)).forEach((q) => rows.push({ ...base, unit_id: null, question_id: q.id }))
    }
    if (!rows.length) {
      setBusy(false)
      return setMsg({ ok: false, text: '選擇的單元裡沒有勾選任何題目' })
    }
    const { data, error } = await supabase.from('assignments').insert(rows).select('id')
    if (error || !data) {
      setBusy(false)
      return setMsg({ ok: false, text: errText(error) })
    }
    const recs = data.flatMap((a) => [...pickedStudents].map((sid) => ({ assignment_id: a.id, student_id: sid })))
    const { error: e2 } = await supabase.from('assignment_recipients').insert(recs)
    setBusy(false)
    if (e2) return setMsg({ ok: false, text: errText(e2) })
    setMsg({ ok: true, text: `已指派給 ${pickedStudents.size} 位學生` })
    setPickedUnits(new Set())
    setPickedQs({})
    setExpandUnit(null)
    setPickedStudents(new Set())
    setDue('')
    load()
  }

  const remove = async (a: Assignment) => {
    if (!confirm('確定刪除這個指派？學生的提交紀錄會保留。')) return
    const { error } = await supabase.from('assignments').delete().eq('id', a.id)
    setMsg(error ? { ok: false, text: errText(error) } : { ok: true, text: '已刪除指派' })
    load()
  }

  const label = (a: Assignment) => {
    if (a.unit_id) {
      const u = units.find((x) => x.id === a.unit_id)
      return u ? `${u.code} ${u.title}` : '（單元已刪除）'
    }
    const q = questions.find((x) => x.id === a.question_id)
    return q ? `${q.code} ${q.title}` : '（題目已刪除）'
  }
  const recipientCount = (a: Assignment) => {
    const ids = new Set<string>()
    recipients.filter((r) => r.assignment_id === a.id).forEach((r) => {
      if (r.student_id) ids.add(r.student_id)
      if (r.group_id) members.filter((m) => m.group_id === r.group_id).forEach((m) => ids.add(m.student_id))
    })
    return ids.size
  }

  return (
    <div className="page narrow">
      <h2>指派</h2>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}

      <section className="card assign-form">
        <div className="step-title">選擇單元</div>
        <div className="pick-grid">
          {units.map((u) => {
            const on = pickedUnits.has(u.id)
            const total = questions.filter((q) => q.unit_id === u.id).length
            const sel = pickedQs[u.id]
            return (
              <div key={u.id} className={`pick ${on ? 'on' : ''}`}>
                <label>
                  <input type="checkbox" checked={on} onChange={() => toggleUnit(u.id)} />
                  <span className="unit-code">{u.code}</span> {u.title.replace(/^第\d+類：/, '')}
                </label>
                {on && (
                  <button className="link-btn small" onClick={() => setExpandUnit(expandUnit === u.id ? null : u.id)}>
                    {sel && sel.size !== total ? `已選 ${sel.size}/${total} 題` : `全部 ${total} 題`} ▾
                  </button>
                )}
              </div>
            )
          })}
        </div>
        {expandUnit && pickedUnits.has(expandUnit) && (
          <div className="q-picker">
            {questions.filter((q) => q.unit_id === expandUnit).map((q) => {
              const sel = pickedQs[expandUnit]
              return (
                <label key={q.id} className="check">
                  <input type="checkbox" checked={!sel || sel.has(q.id)} onChange={() => toggleQ(expandUnit, q.id)} />
                  <code>{q.code}</code> {q.title}
                </label>
              )
            })}
          </div>
        )}

        <div className="step-title">選擇學生 <span className="muted small">已選 {pickedStudents.size} 位</span></div>
        {!myStudents.length && <p className="muted">還沒有學生，請先到「學生與群組」建立。</p>}
        {myStudents.length > 0 && (
          <>
            <div className="quick-select">
              <button className="btn small" onClick={() => setPickedStudents(pickedStudents.size === myStudents.length ? new Set() : new Set(myStudents.map((s) => s.id)))}>
                {pickedStudents.size === myStudents.length ? '取消全選' : '全部學生'}
              </button>
              {myGroups.map((g) => (
                <button key={g.id} className="btn small" onClick={() => selectGroup(g.id)}>{g.name}</button>
              ))}
            </div>
            <div className="pick-grid students">
              {myStudents.map((s) => (
                <label key={s.id} className={`pick ${pickedStudents.has(s.id) ? 'on' : ''}`}>
                  <input type="checkbox" checked={pickedStudents.has(s.id)} onChange={() => setPickedStudents(toggleSet(pickedStudents, s.id))} />
                  {s.display_name} <span className="muted small">{s.username}</span>
                </label>
              ))}
            </div>
          </>
        )}

        <div className="assign-foot">
          <label className="muted small">截止時間（選填）<input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
          <button className="btn primary" onClick={create} disabled={busy}>{busy ? '指派中…' : '確認指派'}</button>
        </div>
      </section>

      <h3>已指派</h3>
      {!myAssignments.length && <p className="muted">還沒有指派。</p>}
      {myAssignments.map((a) => (
        <AssignmentRow key={a.id} a={a} label={label(a)} count={recipientCount(a)} onDelete={() => remove(a)} />
      ))}
    </div>
  )
}

function AssignmentRow({ a, label, count, onDelete }: { a: Assignment; label: string; count: number; onDelete: () => void }) {
  const [open, setOpen] = useState(false)
  const [rows, setRows] = useState<ProgressRow[] | null>(null)
  const [err, setErr] = useState<string | null>(null)

  const toggle = async () => {
    const next = !open
    setOpen(next)
    if (next) {
      const { data, error } = await supabase.rpc('assignment_progress', { p_assignment_id: a.id })
      if (error) setErr(errText(error))
      else setRows(data as ProgressRow[])
    }
  }
  const done = rows?.filter((r) => r.total > 0 && r.completed === r.total).length

  return (
    <div className="card assignment-card">
      <div className="assignment-head">
        <button className="link-btn strong" onClick={toggle}>{open ? '▾' : '▸'} {label}</button>
        <span className="muted small">
          {count} 位學生 · {fmtDate(a.created_at, false)}
          {a.due_at && <> · <span className={isOverdue(a.due_at) ? 'bad-text' : ''}>截止 {fmtDate(a.due_at)}</span></>}
        </span>
        <button className="link-btn danger small" onClick={onDelete}>刪除</button>
      </div>
      {open && (
        <div className="progress-table">
          {err && <p className="error">{err}</p>}
          {rows && !rows.length && <p className="muted">這個指派目前沒有學生。</p>}
          {rows && rows.length > 0 && (
            <>
              <p className="small">全部完成：<strong>{done}</strong> / {rows.length} 人</p>
              <table className="data-table">
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.student_id}>
                      <td>{r.display_name} <span className="muted small">{r.username}</span></td>
                      <td>
                        <span className="bar"><span className="bar-fill" style={{ width: `${r.total ? (r.completed / r.total) * 100 : 0}%` }} /></span>
                        {r.completed} / {r.total}
                      </td>
                      <td className="muted small">{r.last_activity ? fmtDate(r.last_activity) : '尚未開始'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </div>
  )
}
