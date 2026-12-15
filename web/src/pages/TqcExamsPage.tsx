import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Group, GroupMember, Question, StudentProfile, Unit } from '../lib/types'
import { examClosed, fmtScore, splitPoints, type TqcExam, type TqcExamItem, type TqcExamRecipient } from '../lib/tqcExam'

// TQC 考試專區：學生看派給自己的考試；老師建立考試、派給班級或學生
export default function TqcExamsPage() {
  const { profile } = useAuth()
  return profile?.role === 'student' ? <StudentExams /> : <TeacherExams />
}

// ── 學生 ──
export function StudentExams({ compact = false }: { compact?: boolean }) {
  const { profile } = useAuth()
  const [exams, setExams] = useState<TqcExam[] | null>(null)
  const [items, setItems] = useState<TqcExamItem[]>([])
  const [subs, setSubs] = useState<{ exam_id: string; question_id: string; passed_count: number; total_count: number; io_passed: boolean }[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    if (!profile) return
    Promise.all([
      supabase.from('tqc_exams').select('*').order('created_at', { ascending: false }),
      supabase.from('tqc_exam_items').select('*'),
      supabase.from('submissions').select('exam_id, question_id, passed_count, total_count, io_passed').eq('student_id', profile.id).not('exam_id', 'is', null),
    ]).then(([e, i, s]) => {
      if (e.error) setError(e.error.message)
      setExams((e.data as TqcExam[]) ?? [])
      setItems((i.data as TqcExamItem[]) ?? [])
      setSubs((s.data as typeof subs) ?? [])
    })
  }, [profile])
  const rows = (exams ?? []).map((e) => {
    const qs = items.filter((i) => i.exam_id === e.id)
    const mine = (qid: string) => subs.filter((p) => p.exam_id === e.id && p.question_id === qid)
    // 每題只能交一次：全部題目都交了就算「完成考試」（不管有沒有截止時間、有沒有全對）
    const done = qs.filter((q) => mine(q.question_id).length > 0).length
    // 每題得分 = 配分 × 最佳通過檢查點 ÷ 檢查點總數
    const score = qs.reduce((sum, q) => {
      const best = mine(q.question_id).reduce((m, p) => Math.max(m, p.total_count ? p.passed_count / p.total_count : 0), 0)
      return sum + Math.round(Number(q.points) * best * 10) / 10
    }, 0)
    return { e, total: qs.length, done, score, closed: examClosed(e), finished: qs.length > 0 && done === qs.length }
  })
  const list = compact ? rows.filter((r) => !r.closed && !r.finished) : rows
  if (error) return <section className="card"><h3>📝 TQC 考試</h3><p className="error">讀不到考試：{error}。請管理員確認已執行 015_tqc_exams.sql。</p></section>
  const body = (
    <>
      {!exams && <p className="muted">載入中…</p>}
      {exams && !list.length && <p className="muted">目前沒有考試。</p>}
      <ul className="tqc-exam-list">
        {list.map(({ e, total, done, score, closed, finished }) => (
          <li key={e.id}>
            <Link to={`/tqc/exam/${e.id}`} className="tqc-exam-item">
              <span className="tqc-exam-title">📝 {e.title}</span>
              <span className={finished ? 'good-text' : 'muted'}>{finished ? '🎉 已完成考試' : `已交 ${done}/${total} 題`}・<strong>{fmtScore(score)}</strong> / {fmtScore(e.total_score)} 分</span>
              <span className={`small ${closed && !finished ? 'bad-text' : 'muted'}`}>{finished ? '' : e.due_at ? `${closed ? '已截止' : '截止'} ${fmtDate(e.due_at)}` : '沒有截止時間'}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
  if (compact)
    return (
      <section className="card tqc-exam-home">
        <h3>📝 TQC 考試{exams && list.length > 0 && `（${list.length} 份還沒完成）`}</h3>
        {exams && !list.length ? <p className="muted">目前沒有要做的考試。<Link to="/tqc/exams">看全部考試 →</Link></p> : body}
      </section>
    )
  return (
    <div className="page">
      <div className="tasks-head"><h2>📝 TQC 考試專區</h2></div>
      <p className="muted">老師派給你的上機考試。考試題目<strong>沒有提示</strong>，要靠自己完成。每題<strong>只能提交一次</strong>，提交後不能修改；依通過的檢查點（測資）數給分。</p>
      {body}
    </div>
  )
}

// ── 老師／管理員 ──
function TeacherExams() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const [units, setUnits] = useState<Unit[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [exams, setExams] = useState<TqcExam[]>([])
  const [items, setItems] = useState<TqcExamItem[]>([])
  const [recipients, setRecipients] = useState<TqcExamRecipient[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [busy, setBusy] = useState(false)

  const [title, setTitle] = useState('')
  const [due, setDue] = useState('')
  const [totalScore, setTotalScore] = useState('100')
  const [unitId, setUnitId] = useState('')
  const [picked, setPicked] = useState<string[]>([]) // 依加入順序
  const [pickedGroups, setPickedGroups] = useState<Set<string>>(new Set())
  const [pickedStudents, setPickedStudents] = useState<Set<string>>(new Set())

  const load = useCallback(async () => {
    const r = await Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order, is_published').order('sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('tqc_exams').select('*').order('created_at', { ascending: false }),
      supabase.from('tqc_exam_items').select('*'),
      supabase.from('tqc_exam_recipients').select('*'),
    ])
    const err = r.find((x) => x.error)?.error
    if (err) setMsg({ ok: false, text: errText(err) + (err.message?.includes('tqc_exam') ? '（請先在 Supabase 執行 015_tqc_exams.sql）' : '') })
    setUnits((r[0].data as Unit[]) ?? [])
    setQuestions(((r[1].data as Question[]) ?? []).filter((q) => q.is_published))
    setGroups((r[2].data as Group[]) ?? [])
    setMembers((r[3].data as GroupMember[]) ?? [])
    setStudents((r[4].data as StudentProfile[]) ?? [])
    setExams((r[5].data as TqcExam[]) ?? [])
    setItems((r[6].data as TqcExamItem[]) ?? [])
    setRecipients((r[7].data as TqcExamRecipient[]) ?? [])
  }, [])
  useEffect(() => { load() }, [load])

  const myGroups = groups.filter((g) => isAdmin || g.teacher_id === profile?.id)
  const myGroupIds = new Set(myGroups.map((g) => g.id))
  const myStudents = students.filter((s) => isAdmin || s.created_by === profile?.id || members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id)))
  const qById = useMemo(() => new Map(questions.map((q) => [q.id, q])), [questions])
  const unitQs = questions.filter((q) => q.unit_id === unitId)
  const toggleQ = (id: string) => setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]))
  const toggle = (set: Set<string>, id: string, fn: (s: Set<string>) => void) => {
    const n = new Set(set)
    if (n.has(id)) n.delete(id)
    else n.add(id)
    fn(n)
  }

  const total = Number(totalScore)
  const pts = splitPoints(total > 0 ? total : 0, picked.length)
  const create = async () => {
    setMsg(null)
    if (!title.trim()) return setMsg({ ok: false, text: '請輸入考試名稱' })
    if (!picked.length) return setMsg({ ok: false, text: '請至少選一題' })
    if (!pickedGroups.size && !pickedStudents.size) return setMsg({ ok: false, text: '請選擇要派給哪些班級或學生' })
    if (!(total > 0)) return setMsg({ ok: false, text: '總分要大於 0' })
    setBusy(true)
    const { data, error } = await supabase.from('tqc_exams')
      .insert({ teacher_id: profile!.id, title: title.trim(), due_at: due ? new Date(due).toISOString() : null, total_score: total }).select('id').single()
    if (error || !data) { setBusy(false); return setMsg({ ok: false, text: errText(error) }) }
    const id = (data as { id: string }).id
    const e1 = (await supabase.from('tqc_exam_items').insert(picked.map((qid, i) => ({ exam_id: id, question_id: qid, sort_order: i + 1, points: pts[i] })))).error
    const e2 = e1 ? null : (await supabase.from('tqc_exam_recipients').insert([
      ...[...pickedGroups].map((g) => ({ exam_id: id, group_id: g })),
      ...[...pickedStudents].map((s) => ({ exam_id: id, student_id: s })),
    ])).error
    setBusy(false)
    if (e1 || e2) {
      await supabase.from('tqc_exams').delete().eq('id', id)
      return setMsg({ ok: false, text: errText(e1 ?? e2) })
    }
    setMsg({ ok: true, text: `已建立考試「${title.trim()}」（${picked.length} 題，總分 ${fmtScore(total)} 分）` })
    setTitle(''); setDue(''); setTotalScore('100'); setPicked([]); setPickedGroups(new Set()); setPickedStudents(new Set())
    load()
  }

  const remove = async (e: TqcExam) => {
    if (!confirm(`確定刪除考試「${e.title}」？學生的提交紀錄會保留，但不再算在這份考試。`)) return
    const { error } = await supabase.from('tqc_exams').delete().eq('id', e.id)
    if (error) return setMsg({ ok: false, text: errText(error) })
    load()
  }

  const studentCount = (examId: string) => {
    const set = new Set<string>()
    recipients.filter((r) => r.exam_id === examId).forEach((r) => {
      if (r.student_id) set.add(r.student_id)
      if (r.group_id) members.filter((m) => m.group_id === r.group_id).forEach((m) => set.add(m.student_id))
    })
    return set.size
  }
  const targetNames = (examId: string) => recipients.filter((r) => r.exam_id === examId)
    .map((r) => r.group_id ? `👥 ${groups.find((g) => g.id === r.group_id)?.name ?? '班級'}` : students.find((s) => s.id === r.student_id)?.display_name ?? '學生')
    .join('、')
  const mine = exams.filter((e) => isAdmin || e.teacher_id === profile?.id)

  return (
    <div className="page">
      <div className="tasks-head"><h2>📝 TQC 考試專區</h2></div>
      <p className="muted">把幾題 TQC 實戰題組成一份考試派給學生。考試中<strong>沒有提示</strong>；考試的提交另外記錄，不會影響學生平常練習的進度。</p>

      <section className="card assign-form tqc-exam-form">
        <h3>建立考試</h3>
        <div className="form-row">
          <label className="field-label">1. 考試名稱</label>
          <div className="tqc-exam-meta">
            <input placeholder="例：期中上機考" value={title} onChange={(e) => setTitle(e.target.value)} />
            <label className="muted">總分 <input className="score-input" type="number" min="1" step="1" value={totalScore} onChange={(e) => setTotalScore(e.target.value)} /> 分</label>
            <label className="muted">截止時間（選填） <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
          </div>
        </div>
        <div className="form-row">
          <label className="field-label">2. 考試題目</label>
          <div>
            <select value={unitId} onChange={(e) => setUnitId(e.target.value)}>
              <option value="">選擇單元，再勾選題目…</option>
              {units.map((u) => <option key={u.id} value={u.id}>{u.code} {u.title}</option>)}
            </select>
            {unitId && (
              <div className="check-grid">
                {unitQs.map((q) => (
                  <label key={q.id} className="check">
                    <input type="checkbox" checked={picked.includes(q.id)} onChange={() => toggleQ(q.id)} /> <code>{q.code}</code> {q.title}
                  </label>
                ))}
              </div>
            )}
            <div className="tqc-exam-picked">
              <p className="muted small exam-score-note">學生每題只能提交一次；得分 = 配分 × 通過的檢查點（測資）數 ÷ 檢查點總數。</p>
              <strong>已選 {picked.length} 題{picked.length > 0 && total > 0 && `（總分 ${fmtScore(total)} 分平均分配）`}：</strong>
              {!picked.length && <span className="muted">可以從不同單元挑題目</span>}
              {picked.map((id, i) => (
                <span key={id} className="chip">
                  {i + 1}. {qById.get(id)?.code} {qById.get(id)?.title}{total > 0 && <b className="chip-pts">{fmtScore(pts[i])} 分</b>}
                  <button className="chip-x" aria-label="移除" onClick={() => toggleQ(id)}>×</button>
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="form-row">
          <label className="field-label">3. 派給誰</label>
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
        <button className="btn primary" onClick={create} disabled={busy}>{busy ? '建立中…' : '📝 建立並派發考試'}</button>
        {msg && <p className={msg.ok ? 'ok-text' : 'error'}>{msg.text}</p>}
      </section>

      <section className="card">
        <h3>{isAdmin ? '所有考試' : '我建立的考試'}</h3>
        {!mine.length ? <p className="muted">還沒有考試。</p> : (
          <table className="data-table tqc-exam-table">
            <thead><tr><th>考試</th><th>題數</th><th>總分</th><th>對象</th><th>截止</th><th></th></tr></thead>
            <tbody>
              {mine.map((e) => (
                <tr key={e.id}>
                  <td><Link to={`/tqc/exam/${e.id}`}>{e.title}</Link></td>
                  <td>{items.filter((i) => i.exam_id === e.id).length}</td>
                  <td>{fmtScore(e.total_score)}</td>
                  <td className="small">{targetNames(e.id)}（{studentCount(e.id)} 人）</td>
                  <td className={`small ${examClosed(e) ? 'bad-text' : 'muted'}`}>{e.due_at ? fmtDate(e.due_at) : '—'}</td>
                  <td className="actions">
                    <Link className="btn small" to={`/tqc/exam/${e.id}`}>看成績</Link>
                    <button className="btn small danger" onClick={() => remove(e)}>刪除</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
