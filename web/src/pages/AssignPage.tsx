import { useCallback, useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type {
  Assignment, AssignmentRecipient, Group, GroupMember, ProgressRow, Question, StudentProfile, Unit,
} from '../lib/types'

type Target = 'unit' | 'questions'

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

  // 表單
  const [target, setTarget] = useState<Target>('unit')
  const [unitId, setUnitId] = useState('')
  const [pickedQs, setPickedQs] = useState<Set<string>>(new Set())
  const [pickedGroups, setPickedGroups] = useState<Set<string>>(new Set())
  const [pickedStudents, setPickedStudents] = useState<Set<string>>(new Set())
  const [title, setTitle] = useState('')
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
  const myAssignments = useMemo(
    () => (isAdmin ? assignments : assignments.filter((a) => a.teacher_id === profile?.id)),
    [assignments, isAdmin, profile],
  )
  const unitQs = questions.filter((q) => q.unit_id === unitId)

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
    if (!pickedGroups.size && !pickedStudents.size) return setMsg({ ok: false, text: '請選擇要指派給哪些群組或學生' })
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
    if (e2) return setMsg({ ok: false, text: errText(e2) })
    setMsg({ ok: true, text: `指派完成（${rows.length} 項）` })
    setPickedQs(new Set())
    setPickedGroups(new Set())
    setPickedStudents(new Set())
    setTitle('')
    setDue('')
    load()
  }

  const remove = async (a: Assignment) => {
    if (!confirm('確定刪除這個指派？學生的提交紀錄會保留，但任務清單裡不會再看到它。')) return
    const { error } = await supabase.from('assignments').delete().eq('id', a.id)
    setMsg(error ? { ok: false, text: errText(error) } : { ok: true, text: '已刪除指派' })
    load()
  }

  const targetLabel = (a: Assignment) => {
    if (a.unit_id) {
      const u = units.find((x) => x.id === a.unit_id)
      return u ? `整個單元：${u.code} ${u.title}` : '（單元已刪除）'
    }
    const q = questions.find((x) => x.id === a.question_id)
    return q ? `單題：${q.code} ${q.title}` : '（題目已刪除）'
  }
  const recipientLabel = (a: Assignment) =>
    recipients
      .filter((r) => r.assignment_id === a.id)
      .map((r) => r.group_id
        ? `👥 ${groups.find((g) => g.id === r.group_id)?.name ?? '（群組已刪除）'}`
        : students.find((s) => s.id === r.student_id)?.display_name ?? '（學生已刪除）')
      .join('、')

  return (
    <div className="page">
      <h2>指派題目</h2>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}

      <section className="card assign-form">
        <h3>新增指派</h3>
        <div className="form-row">
          <label className="field-label">1. 指派內容</label>
          <div>
            <label className="radio"><input type="radio" checked={target === 'unit'} onChange={() => setTarget('unit')} /> 整個單元</label>
            <label className="radio"><input type="radio" checked={target === 'questions'} onChange={() => setTarget('questions')} /> 指定題目</label>
            <select value={unitId} onChange={(e) => { setUnitId(e.target.value); setPickedQs(new Set()) }}>
              <option value="">選擇單元…</option>
              {units.map((u) => <option key={u.id} value={u.id}>{u.code} {u.title}</option>)}
            </select>
            {target === 'questions' && unitId && (
              <div className="check-grid">
                {unitQs.map((q) => (
                  <label key={q.id} className="check">
                    <input type="checkbox" checked={pickedQs.has(q.id)} onChange={() => toggle(pickedQs, q.id, setPickedQs)} />
                    <code>{q.code}</code> {q.title}
                  </label>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="form-row">
          <label className="field-label">2. 指派對象</label>
          <div>
            {!myGroups.length && !myStudents.length && <p className="muted">還沒有群組或學生，請先到「學生與群組」建立。</p>}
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
          <label className="field-label">3. 其他（選填）</label>
          <div className="inline-form">
            <input placeholder="指派名稱，例：第一週作業" value={title} onChange={(e) => setTitle(e.target.value)} />
            <label className="muted">截止時間 <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
          </div>
        </div>
        <button className="btn primary" onClick={create} disabled={busy}>{busy ? '指派中…' : '確認指派'}</button>
      </section>

      <h3>已指派（{myAssignments.length}）</h3>
      {!myAssignments.length && <p className="muted">還沒有指派。</p>}
      {myAssignments.map((a) => (
        <AssignmentCard key={a.id} a={a} target={targetLabel(a)} recipients={recipientLabel(a)} onDelete={() => remove(a)} />
      ))}
    </div>
  )
}

function AssignmentCard({ a, target, recipients, onDelete }: { a: Assignment; target: string; recipients: string; onDelete: () => void }) {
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

  const done = rows?.filter((r) => r.total > 0 && r.completed === r.total).length ?? 0
  return (
    <div className="card assignment-card">
      <div className="assignment-head">
        <button className="link-btn strong" onClick={toggle}>{open ? '▾' : '▸'} {a.title || target}</button>
        <span className="row-actions">
          <button className="link-btn danger" onClick={onDelete}>刪除</button>
        </span>
      </div>
      <div className="muted small">
        {a.title && <>{target} · </>}對象：{recipients || '（無）'} · 指派於 {fmtDate(a.created_at)}
        {a.due_at && <> · <span className={isOverdue(a.due_at) ? 'bad-text' : ''}>截止 {fmtDate(a.due_at)}</span></>}
      </div>
      {open && (
        <div className="progress-table">
          {err && <p className="error">{err}</p>}
          {rows && !rows.length && <p className="muted">這個指派目前沒有學生（群組可能是空的）。</p>}
          {rows && rows.length > 0 && (
            <>
              <p className="small">全部完成：<strong>{done}</strong> / {rows.length} 人</p>
              <table className="data-table">
                <thead>
                  <tr><th>學生</th><th>已完成</th><th>通過測資待確認</th><th>進行中</th><th>最後活動</th></tr>
                </thead>
                <tbody>
                  {rows.map((r) => {
                    const pct = r.total ? Math.round((r.completed / r.total) * 100) : 0
                    return (
                      <tr key={r.student_id}>
                        <td>{r.display_name} <span className="muted">{r.username}</span></td>
                        <td>
                          <div className="bar"><div className="bar-fill" style={{ width: `${pct}%` }} /></div>
                          {r.completed} / {r.total}
                        </td>
                        <td>{r.io_passed || ''}</td>
                        <td>{r.in_progress || ''}</td>
                        <td className="muted">{r.last_activity ? fmtDate(r.last_activity) : '尚未開始'}</td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </>
          )}
        </div>
      )}
    </div>
  )
}
