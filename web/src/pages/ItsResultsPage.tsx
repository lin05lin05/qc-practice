import { translateWorkbook } from '../i18n'
import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Group, GroupMember, StudentProfile } from '../lib/types'
import { ATTEMPT_KIND, attemptWhere, pctText, scoreTone, type ItsAttempt, type ItsExam, type ItsQuestion, type ItsSection, type ItsState } from '../lib/its'
import { Inline } from '../components/ItsQuestionCard'

type QLite = Pick<ItsQuestion, 'id' | 'section_id' | 'code' | 'stem' | 'sort_order'>

// 老師：ITS 觀念題成績（每位學生各小節最佳成績、作答紀錄、錯題本、全班最常錯的題目）
export default function ItsResultsPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const nav = useNavigate()
  const [data, setData] = useState<{
    sections: ItsSection[]; questions: QLite[]; groups: Group[]; members: GroupMember[]
    students: StudentProfile[]; attempts: ItsAttempt[]; state: ItsState[]; exams: ItsExam[]
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [groupId, setGroupId] = useState('')
  const [studentId, setStudentId] = useState('')
  const [openQ, setOpenQ] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)

  useEffect(() => {
    Promise.all([
      supabase.from('its_sections').select('*').order('sort_order'),
      supabase.from('its_questions').select('id, section_id, code, stem, sort_order'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
      supabase.from('its_attempts').select('*').order('created_at', { ascending: false }),
      supabase.from('its_question_state').select('*'),
      supabase.from('its_exams').select('*').order('sort_order'),
    ]).then((r) => {
      const err = r.find((x) => x.error)?.error
      if (err) setError(errText(err))
      setData({
        sections: (r[0].data as ItsSection[]) ?? [], questions: (r[1].data as QLite[]) ?? [],
        groups: (r[2].data as Group[]) ?? [], members: (r[3].data as GroupMember[]) ?? [],
        students: (r[4].data as StudentProfile[]) ?? [], attempts: (r[5].data as ItsAttempt[]) ?? [],
        state: (r[6].data as ItsState[]) ?? [], exams: (r[7].data as ItsExam[]) ?? [],
      })
    })
  }, [])

  const c = useMemo(() => {
    if (!data) return null
    const myGroups = data.groups.filter((g) => isAdmin || g.teacher_id === profile?.id)
    const myGroupIds = new Set(myGroups.map((g) => g.id))
    let students = data.students.filter((s) => isAdmin || s.created_by === profile?.id || data.members.some((m) => m.student_id === s.id && myGroupIds.has(m.group_id)))
    if (groupId) students = students.filter((s) => data.members.some((m) => m.group_id === groupId && m.student_id === s.id))
    const studentOptions = students
    if (studentId) students = students.filter((s) => s.id === studentId)
    const sids = new Set(students.map((s) => s.id))
    const attempts = data.attempts.filter((a) => sids.has(a.student_id))
    const state = data.state.filter((s) => sids.has(s.student_id))
    const qById = new Map(data.questions.map((q) => [q.id, q]))

    // 每位學生 × 小節：最佳一次（一般練習）
    const best = new Map<string, ItsAttempt>()
    const tries = new Map<string, number>()
    for (const a of attempts) {
      const target = a.mode === 'exam' ? a.exam_id : a.mode === 'normal' ? a.section_id : null
      if (!target) continue
      const k = `${a.student_id}|${target}`
      tries.set(k, (tries.get(k) ?? 0) + 1)
      const b = best.get(k)
      if (!b || a.score / a.total > b.score / b.total) best.set(k, a)
    }
    const wrongNow = new Map<string, ItsState[]>() // student → 目前錯題
    for (const s of state) if (!s.last_correct && qById.has(s.question_id)) wrongNow.set(s.student_id, [...(wrongNow.get(s.student_id) ?? []), s])
    const retries = new Map<string, number>()
    attempts.filter((a) => a.mode === 'retry').forEach((a) => retries.set(a.student_id, (retries.get(a.student_id) ?? 0) + 1))

    // 全班最常錯：目前仍答錯的人數，其次累計錯誤次數
    const qAgg = new Map<string, { wrongNow: string[]; wrongTotal: number; answered: number }>()
    for (const s of state) {
      const g = qAgg.get(s.question_id) ?? { wrongNow: [], wrongTotal: 0, answered: 0 }
      g.answered++
      g.wrongTotal += s.wrong_count
      if (!s.last_correct) g.wrongNow.push(s.student_id)
      qAgg.set(s.question_id, g)
    }
    const hardest = [...qAgg.entries()]
      .filter(([qid, g]) => qById.has(qid) && g.wrongTotal > 0)
      .sort((a, b) => b[1].wrongNow.length - a[1].wrongNow.length || b[1].wrongTotal - a[1].wrongTotal)
      .slice(0, 10)
      .map(([qid, g]) => ({ q: qById.get(qid)!, ...g }))

    const practiced = new Set(attempts.map((a) => a.student_id)).size
    const lastRight = state.filter((s) => s.last_correct).length
    return { myGroups, students, studentOptions, attempts, best, tries, wrongNow, retries, hardest, practiced, lastRight, answered: state.length, qById }
  }, [data, groupId, studentId, isAdmin, profile])

  if (error) return <div className="center-msg error">{error}</div>
  if (!data || !c) return <div className="center-msg">計算中…</div>
  const { sections, exams } = data
  const cols: { id: string; code: string; title: string }[] = [...sections, ...exams]
  const nameOf = new Map(data.students.map((s) => [s.id, s.display_name]))
  const sel = studentId ? c.students[0] : null

  const doExport = async () => {
    setExporting(true)
    try {
      const ExcelJS = (await import('exceljs')).default
      const wb = new ExcelJS.Workbook()
      wb.creator = '程式訓練基地'
      const ws = wb.addWorksheet('最佳成績')
      ws.addRow(['帳號', '姓名', ...cols.map((s) => `${s.code} ${s.title}`), '錯題本題數', '錯題再考次數'])
      for (const st of c.students) {
        ws.addRow([st.username, st.display_name,
          ...cols.map((s) => { const b = c.best.get(`${st.id}|${s.id}`); return b ? `${b.score}/${b.total}` : '' }),
          c.wrongNow.get(st.id)?.length ?? 0, c.retries.get(st.id) ?? 0])
      }
      ws.getRow(1).font = { bold: true }
      ws.views = [{ state: 'frozen', xSplit: 2, ySplit: 1 }]
      const ws2 = wb.addWorksheet('作答紀錄')
      ws2.addRow(['時間', '帳號', '姓名', '小節', '類型', '得分', '題數', '答對率'])
      for (const a of c.attempts) {
        const st = data.students.find((s) => s.id === a.student_id)
        ws2.addRow([fmtDate(a.created_at), st?.username, st?.display_name, attemptWhere(a, sections, exams), ATTEMPT_KIND[a.mode], a.score, a.total, pctText(a.score, a.total)])
      }
      ws2.getRow(1).font = { bold: true }
      translateWorkbook(wb as never)
      const buf = await wb.xlsx.writeBuffer()
      const url = URL.createObjectURL(new Blob([buf], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `ITS成績_${new Date().toISOString().slice(0, 10)}.xlsx`
      a.click()
      URL.revokeObjectURL(url)
    } finally {
      setExporting(false)
    }
  }

  return (
    <div className="page its-results">
      <div className="tasks-head">
        <h2>ITS 觀念題成績</h2>
        <span className="inline-form">
          <Link className="btn small" to="/its">👀 預覽題目</Link>
          <button className="btn small" onClick={doExport} disabled={exporting}>{exporting ? '匯出中…' : '⬇ 匯出 Excel'}</button>
        </span>
      </div>
      <div className="inline-form">
        <select value={groupId} onChange={(e) => { setGroupId(e.target.value); setStudentId('') }}>
          <option value="">全部班級</option>
          {c.myGroups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
        <select value={studentId} onChange={(e) => setStudentId(e.target.value)}>
          <option value="">全部學生</option>
          {c.studentOptions.map((s) => <option key={s.id} value={s.id}>{s.display_name}（{s.username}）</option>)}
        </select>
      </div>

      <div className="stat-cards">
        <div className="card stat"><div className="stat-num">{c.students.length}</div><div className="muted small">位學生</div></div>
        <div className="card stat"><div className="stat-num">{c.practiced}</div><div className="muted small">位有練習</div></div>
        <div className="card stat"><div className="stat-num">{c.answered ? pctText(c.lastRight, c.answered) : '—'}</div><div className="muted small">目前答對率</div></div>
        <div className="card stat"><div className="stat-num">{c.attempts.length}</div><div className="muted small">次作答</div></div>
      </div>

      <section className="card">
        <h3>各小節與模擬試題最佳成績 <span className="muted small">M1～M4 是模擬試題；點格子看那一次的作答詳解</span></h3>
        <div className="table-scroll">
          <table className="data-table its-matrix">
            <thead>
              <tr>
                <th>學生</th>
                {cols.map((s) => <th key={s.id} title={s.title} className={exams.some((e) => e.id === s.id) ? 'exam-col' : ''}>{s.code}</th>)}
                <th>錯題本</th>
              </tr>
            </thead>
            <tbody>
              {c.students.map((st) => (
                <tr key={st.id}>
                  <td className="nowrap"><button className="link-btn" onClick={() => setStudentId(st.id)}>{st.display_name}</button></td>
                  {cols.map((s) => {
                    const b = c.best.get(`${st.id}|${s.id}`)
                    return (
                      <td key={s.id} className={b ? `cell-its tone-${scoreTone(b.score, b.total)} clickable` : 'cell-its muted'}
                        onClick={() => b && nav(`/its/a/${b.id}`)} title={b ? `做過 ${c.tries.get(`${st.id}|${s.id}`)} 次` : '還沒做'}>
                        {b ? `${b.score}/${b.total}` : '—'}
                      </td>
                    )
                  })}
                  <td className={c.wrongNow.get(st.id)?.length ? 'bad-text' : 'muted'}>{c.wrongNow.get(st.id)?.length ?? 0} 題</td>
                </tr>
              ))}
              {!c.students.length && <tr><td colSpan={cols.length + 2} className="muted">沒有學生</td></tr>}
            </tbody>
          </table>
        </div>
      </section>

      {sel && (
        <section className="card">
          <h3>{sel.display_name} 的錯題本（目前還沒答對的題目）</h3>
          {!(c.wrongNow.get(sel.id)?.length) ? <p className="muted">沒有錯題 🎉</p> : (
            <table className="data-table">
              <thead><tr><th>題號</th><th>題目</th><th>錯過次數</th><th>最後作答</th></tr></thead>
              <tbody>
                {c.wrongNow.get(sel.id)!.sort((a, b) => (c.qById.get(a.question_id)!.code).localeCompare(c.qById.get(b.question_id)!.code, undefined, { numeric: true })).map((w) => {
                  const q = c.qById.get(w.question_id)!
                  return (
                    <tr key={w.question_id}>
                      <td><code>{q.code}</code></td>
                      <td className="its-stem-cell"><Inline text={q.stem} /></td>
                      <td>{w.wrong_count}</td>
                      <td className="muted small">{fmtDate(w.updated_at)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          )}
          <p className="muted small">學生可以在「ITS 觀念挑戰題」按「錯題再考」重做這些題目；答對後就會從錯題本移除。已做過錯題再考 {c.retries.get(sel.id) ?? 0} 次。</p>
          <h3>作答紀錄</h3>
          <table className="data-table">
            <thead><tr><th>時間</th><th>範圍</th><th>類型</th><th>得分</th><th></th></tr></thead>
            <tbody>
              {c.attempts.map((a) => {
                return (
                  <tr key={a.id} className="clickable" onClick={() => nav(`/its/a/${a.id}`)}>
                    <td className="muted small">{fmtDate(a.created_at)}</td>
                    <td>{attemptWhere(a, sections, exams)}</td>
                    <td>{a.mode === 'normal' ? '練習' : <span className={`status ${a.mode === 'exam' ? 'rs-resolved' : 'rs-in_progress'}`}>{ATTEMPT_KIND[a.mode]}</span>}</td>
                    <td><b>{a.score}</b> / {a.total}</td>
                    <td className="right"><span className="link-btn">看詳解 →</span></td>
                  </tr>
                )
              })}
              {!c.attempts.length && <tr><td colSpan={5} className="muted">還沒有作答紀錄</td></tr>}
            </tbody>
          </table>
        </section>
      )}

      <section className="card">
        <h3>最常錯的題目</h3>
        {!c.hardest.length ? <p className="muted">還沒有人答錯過 🎉</p> : (
          <table className="data-table">
            <thead><tr><th>題號</th><th>題目</th><th>目前仍答錯</th><th>累計答錯次數</th></tr></thead>
            <tbody>
              {c.hardest.map((h) => (
                <tr key={h.q.id} className="clickable" onClick={() => setOpenQ(openQ === h.q.id ? null : h.q.id)}>
                  <td><code>{h.q.code}</code></td>
                  <td className="its-stem-cell">
                    <Inline text={h.q.stem} />
                    {openQ === h.q.id && <div className="muted small">仍答錯：{h.wrongNow.map((id) => nameOf.get(id)).join('、') || '（無）'}</div>}
                  </td>
                  <td className={h.wrongNow.length ? 'bad-text' : ''}>{h.wrongNow.length} / {h.answered} 人</td>
                  <td>{h.wrongTotal}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
