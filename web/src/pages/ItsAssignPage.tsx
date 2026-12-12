import { Fragment, useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate, isOverdue } from '../lib/format'
import type { Group, GroupMember, StudentProfile } from '../lib/types'
import { assignmentResult, type ItsAssignment, type ItsAttempt, type ItsExam, type ItsSection } from '../lib/its'

interface Recipient { id: string; assignment_id: string; student_id: string | null; group_id: string | null }
type Target = 'section' | 'exam'

// 老師：指派 ITS 小節或模擬試題，並查看完成狀況
export default function ItsAssignPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const nav = useNavigate()
  const [sections, setSections] = useState<ItsSection[]>([])
  const [exams, setExams] = useState<ItsExam[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [assignments, setAssignments] = useState<ItsAssignment[]>([])
  const [recipients, setRecipients] = useState<Recipient[]>([])
  const [attempts, setAttempts] = useState<ItsAttempt[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const [target, setTarget] = useState<Target>('section')
  const [pickedSecs, setPickedSecs] = useState<Set<string>>(new Set())
  const [pickedExams, setPickedExams] = useState<Set<string>>(new Set())
  const [pickedGroups, setPickedGroups] = useState<Set<string>>(new Set())
  const [pickedStudents, setPickedStudents] = useState<Set<string>>(new Set())
  const [title, setTitle] = useState('')
  const [due, setDue] = useState('')
  const [busy, setBusy] = useState(false)
  const [open, setOpen] = useState<string | null>(null)

  const load = useCallback(async () => {
    const r = await Promise.all([
      supabase.from('its_sections').select('*').order('sort_order'),
      supabase.from('its_exams').select('*').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('its_assignments').select('*').order('created_at', { ascending: false }),
      supabase.from('its_assignment_recipients').select('*'),
      supabase.from('its_attempts').select('id, student_id, section_id, exam_id, mode, score, total, created_at, question_ids, answers, correct_ids'),
    ])
    const err = r.find((x) => x.error)?.error
    if (err) setMsg({ ok: false, text: errText(err) })
    setSections((r[0].data as ItsSection[]) ?? [])
    setExams((r[1].data as ItsExam[]) ?? [])
    setGroups((r[2].data as Group[]) ?? [])
    setMembers((r[3].data as GroupMember[]) ?? [])
    setStudents((r[4].data as StudentProfile[]) ?? [])
    setAssignments((r[5].data as ItsAssignment[]) ?? [])
    setRecipients((r[6].data as Recipient[]) ?? [])
    setAttempts((r[7].data as ItsAttempt[]) ?? [])
  }, [])
  useEffect(() => { load() }, [load])

  const myGroups = groups.filter((g) => isAdmin || g.teacher_id === profile?.id)
  const myGroupIds = new Set(myGroups.map((g) => g.id))
  const myStudents = students.filter((s) => isAdmin || s.created_by === profile?.id || members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id)))
  const mine = assignments.filter((a) => isAdmin || a.teacher_id === profile?.id)

  // ── 不准重複指派：選到的每位學生（或空班級本身）都已經有的小節／試題就不列出 ──
  const targetStudents = useMemo(() => {
    const set = new Set(pickedStudents)
    members.forEach((m) => pickedGroups.has(m.group_id) && set.add(m.student_id))
    return set
  }, [pickedStudents, pickedGroups, members])
  const hasTarget = targetStudents.size > 0 || pickedGroups.size > 0
  const hasItem = (a: ItsAssignment, id: string) => a.section_id === id || a.exam_id === id
  const studentHas = useCallback((sid: string, id: string) => {
    const gids = new Set(members.filter((m) => m.student_id === sid).map((m) => m.group_id))
    return assignments.some((a) => hasItem(a, id) && recipients.some((r) => r.assignment_id === a.id && (r.student_id === sid || (r.group_id && gids.has(r.group_id)))))
  }, [members, assignments, recipients])
  const covered = useCallback((id: string) => {
    if (!hasTarget) return false
    if (targetStudents.size) return [...targetStudents].every((sid) => studentHas(sid, id))
    return [...pickedGroups].every((gid) => assignments.some((a) => hasItem(a, id) && recipients.some((r) => r.assignment_id === a.id && r.group_id === gid)))
  }, [hasTarget, targetStudents, pickedGroups, studentHas, assignments, recipients])
  const partial = (id: string) => [...targetStudents].filter((sid) => studentHas(sid, id)).length
  const openSections = sections.filter((x) => !covered(x.id))
  const openExams = exams.filter((x) => !covered(x.id))
  const hiddenCount = target === 'section' ? sections.length - openSections.length : exams.length - openExams.length
  const domains = [...new Set(openSections.map((s) => s.domain_no))].sort((a, b) => a - b)
  useEffect(() => {
    if ([...pickedSecs].some(covered)) setPickedSecs(new Set([...pickedSecs].filter((id) => !covered(id))))
    if ([...pickedExams].some(covered)) setPickedExams(new Set([...pickedExams].filter((id) => !covered(id))))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [targetStudents, pickedGroups, assignments, recipients])

  const toggle = (set: Set<string>, id: string, fn: (s: Set<string>) => void) => {
    const n = new Set(set)
    if (n.has(id)) n.delete(id)
    else n.add(id)
    fn(n)
  }

  const create = async () => {
    const targets = target === 'section' ? [...pickedSecs] : [...pickedExams]
    if (!targets.length) return setMsg({ ok: false, text: target === 'section' ? '請至少選一個小節' : '請至少選一份模擬試題' })
    if (!pickedGroups.size && !pickedStudents.size) return setMsg({ ok: false, text: '請選擇指派對象（班級或學生）' })
    if (targets.some(covered)) return setMsg({ ok: false, text: '選到的對象已經指派過這些內容了，不能重複指派' })
    setBusy(true)
    setMsg(null)
    const rows = targets.map((id) => ({
      teacher_id: profile!.id, title: title.trim() || null, due_at: due ? new Date(due).toISOString() : null,
      section_id: target === 'section' ? id : null, exam_id: target === 'exam' ? id : null,
    }))
    const { data, error } = await supabase.from('its_assignments').insert(rows).select('id')
    if (error) {
      setBusy(false)
      return setMsg({ ok: false, text: errText(error) })
    }
    const recs = ((data as { id: string }[]) ?? []).flatMap((a) => [
      ...[...pickedGroups].map((g) => ({ assignment_id: a.id, group_id: g, student_id: null })),
      ...[...pickedStudents].map((s) => ({ assignment_id: a.id, student_id: s, group_id: null })),
    ])
    const e2 = (await supabase.from('its_assignment_recipients').insert(recs)).error
    setBusy(false)
    if (e2) {
      await supabase.from('its_assignments').delete().in('id', ((data as { id: string }[]) ?? []).map((a) => a.id))
      load()
      return setMsg({ ok: false, text: errText(e2) })
    }
    setMsg({ ok: true, text: `已建立 ${rows.length} 項 ITS 指派` })
    setPickedSecs(new Set())
    setPickedExams(new Set())
    setTitle('')
    setDue('')
    load()
  }

  const remove = async (a: ItsAssignment) => {
    if (!confirm('確定刪除這項指派？學生的作答紀錄會保留。')) return
    const { error } = await supabase.from('its_assignments').delete().eq('id', a.id)
    if (error) return setMsg({ ok: false, text: errText(error) })
    setMsg({ ok: true, text: '已刪除指派' })
    load()
  }

  // 每項指派的對象學生（班級展開）
  const studentsOf = useMemo(() => (aid: string) => {
    const ids = new Set<string>()
    recipients.filter((r) => r.assignment_id === aid).forEach((r) => {
      if (r.student_id) ids.add(r.student_id)
      if (r.group_id) members.filter((m) => m.group_id === r.group_id).forEach((m) => ids.add(m.student_id))
    })
    return students.filter((s) => ids.has(s.id))
  }, [recipients, members, students])

  const recipientText = (aid: string) =>
    recipients.filter((r) => r.assignment_id === aid)
      .map((r) => r.group_id ? `👥 ${groups.find((g) => g.id === r.group_id)?.name ?? '（班級已刪除）'}` : students.find((s) => s.id === r.student_id)?.display_name ?? '（學生已刪除）')
      .join('、')

  const targetName = (a: ItsAssignment) => {
    if (a.exam_id) { const e = exams.find((x) => x.id === a.exam_id); return e ? `模擬試題 ${e.code} ${e.title}` : '模擬試題' }
    const s = sections.find((x) => x.id === a.section_id)
    return s ? `${s.code} ${s.title}` : '小節'
  }

  return (
    <div className="page">
      <h2>指派 ITS 觀念題</h2>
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
            <label className="radio"><input type="radio" checked={target === 'section'} onChange={() => setTarget('section')} /> 單元小節</label>
            <label className="radio"><input type="radio" checked={target === 'exam'} onChange={() => setTarget('exam')} /> 模擬試題（單元混合）</label>
            {target === 'section' ? (
              <div className="its-pick">
                {domains.map((d) => {
                  const list = openSections.filter((s) => s.domain_no === d)
                  const all = list.every((s) => pickedSecs.has(s.id))
                  return (
                    <div key={d} className="its-pick-domain">
                      <label className="check its-pick-all">
                        <input type="checkbox" checked={all} onChange={() => {
                          const n = new Set(pickedSecs)
                          list.forEach((s) => (all ? n.delete(s.id) : n.add(s.id)))
                          setPickedSecs(n)
                        }} /> <b>單元 {d}　{list[0].domain_title}</b>（整個單元）
                      </label>
                      <div className="check-grid">
                        {list.map((s) => (
                          <label key={s.id} className="check">
                            <input type="checkbox" checked={pickedSecs.has(s.id)} onChange={() => toggle(pickedSecs, s.id, setPickedSecs)} />
                            <code>{s.code}</code> {s.title}
                            {partial(s.id) > 0 && <span className="muted small">（{partial(s.id)} 位已指派過）</span>}
                          </label>
                        ))}
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="check-grid">
                {openExams.map((e) => (
                  <label key={e.id} className="check">
                    <input type="checkbox" checked={pickedExams.has(e.id)} onChange={() => toggle(pickedExams, e.id, setPickedExams)} />
                    <code>{e.code}</code> {e.title}（{e.time_limit_min > 0 ? `${e.time_limit_min} 分鐘` : '不限時'}）
                    {partial(e.id) > 0 && <span className="muted small">（{partial(e.id)} 位已指派過）</span>}
                  </label>
                ))}
                {!exams.length && <p className="muted">還沒有模擬試題，請管理員重新匯入 ITS 題庫。</p>}
              </div>
            )}
            {hasTarget && hiddenCount > 0 && <p className="muted small assign-dup-note">已經指派給選到對象的{target === 'section' ? '小節' : '模擬試題'}不會列出（{hiddenCount} 個）。</p>}
            {hasTarget && (target === 'section' ? !openSections.length : !openExams.length) && <p className="muted small">全部都已經指派過了。</p>}
            <p className="muted small">每選一個小節或一份試題會建立一項指派。已經被指派過的學生，原本的進度不會改變。</p>
          </div>
        </div>

        <div className="form-row">
          <label className="field-label">3. 其他（選填）</label>
          <div className="inline-form">
            <input placeholder="指派名稱，例：第二週 ITS 練習" value={title} onChange={(e) => setTitle(e.target.value)} />
            <label className="muted">截止時間 <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
          </div>
        </div>
        <button className="btn primary" onClick={create} disabled={busy}>{busy ? '指派中…' : '確認指派'}</button>
      </section>

      <section className="card">
        <h3>ITS 指派紀錄與完成狀況</h3>
        {!mine.length && <p className="muted">還沒有 ITS 指派。</p>}
        {mine.length > 0 && (
          <table className="data-table">
            <thead><tr><th>內容</th><th>對象</th><th>截止</th><th>完成</th><th>平均最佳</th><th></th></tr></thead>
            <tbody>
              {mine.map((a) => {
                const list = studentsOf(a.id)
                const res = list.map((s) => ({ s, r: assignmentResult(a, attempts, s.id) }))
                const done = res.filter((x) => x.r)
                const avg = done.length ? done.reduce((t, x) => t + x.r!.best.score / x.r!.best.total, 0) / done.length : null
                const isOpen = open === a.id
                return (
                  <Fragment key={a.id}>
                    <tr className="clickable" onClick={() => setOpen(isOpen ? null : a.id)}>
                      <td>{isOpen ? '▾' : '▸'} {a.title ? <><b>{a.title}</b><br /><span className="muted small">{targetName(a)}</span></> : targetName(a)}</td>
                      <td className="small">{recipientText(a.id)}</td>
                      <td className={`small ${a.due_at && isOverdue(a.due_at) ? 'bad-text' : 'muted'}`}>{a.due_at ? fmtDate(a.due_at) : '—'}</td>
                      <td><b>{done.length}</b> / {list.length}</td>
                      <td>{avg === null ? '—' : `${Math.round(avg * 100)}%`}</td>
                      <td className="right"><button className="link-btn danger small" onClick={(e) => { e.stopPropagation(); remove(a) }}>刪除</button></td>
                    </tr>
                    {isOpen && (
                      <tr className="sub-row">
                        <td colSpan={6}>
                          <table className="data-table inner">
                            <tbody>
                              {res.map(({ s, r }) => (
                                <tr key={s.id} className={r ? 'clickable' : ''} onClick={() => r && nav(`/its/a/${r.best.id}`)}>
                                  <td>{s.display_name} <span className="muted small">{s.username}</span></td>
                                  <td>{r ? <span className="status cell-completed">已完成</span> : <span className="status cell-not_started">未完成</span>}</td>
                                  <td>{r ? <>最佳 <b>{r.best.score}/{r.best.total}</b>（做過 {r.count} 次）</> : ''}</td>
                                  <td className="right">{r && <span className="link-btn">看詳解 →</span>}</td>
                                </tr>
                              ))}
                              {!res.length && <tr><td className="muted">沒有對象學生</td></tr>}
                            </tbody>
                          </table>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                )
              })}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
