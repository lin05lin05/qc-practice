import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { fmtDate } from '../lib/format'
import type { GroupMember, Question, StudentProfile } from '../lib/types'
import { examClosed, fmtScore, loadExamResults, type TqcExam, type TqcExamItem, type TqcExamRecipient, type TqcExamResult } from '../lib/tqcExam'

// 一份考試：學生看題目清單與自己的狀況；老師／管理員看每位學生每題的成績與程式碼
export default function TqcExamPage() {
  const { id = '' } = useParams()
  const { profile } = useAuth()
  const isStaff = profile?.role !== 'student'
  const [exam, setExam] = useState<TqcExam | null | undefined>(undefined)
  const [qs, setQs] = useState<Question[]>([])
  const [points, setPoints] = useState<Record<string, number>>({})
  const [results, setResults] = useState<TqcExamResult[]>([])
  const [students, setStudents] = useState<StudentProfile[]>([])
  const [view, setView] = useState<{ sid: string; qid: string } | null>(null)
  const [code, setCode] = useState<{ code: string; passed: number; total: number; at: string } | null>(null)

  useEffect(() => {
    if (!profile) return
    ;(async () => {
      const { data: e } = await supabase.from('tqc_exams').select('*').eq('id', id).maybeSingle()
      setExam((e as TqcExam) ?? null)
      if (!e) return
      const { data: items } = await supabase.from('tqc_exam_items').select('*').eq('exam_id', id).order('sort_order')
      const ids = ((items as TqcExamItem[]) ?? []).map((i) => i.question_id)
      setPoints(Object.fromEntries(((items as TqcExamItem[]) ?? []).map((i) => [i.question_id, Number(i.points)])))
      const { data: q } = await supabase.from('questions').select('id, unit_id, code, title, sort_order').in('id', ids.length ? ids : ['00000000-0000-0000-0000-000000000000'])
      setQs(ids.map((qid) => ((q as Question[]) ?? []).find((x) => x.id === qid)).filter(Boolean) as Question[])
      setResults((await loadExamResults(id)).data)
      if (isStaff) {
        const [r, m, s] = await Promise.all([
          supabase.from('tqc_exam_recipients').select('*').eq('exam_id', id),
          supabase.from('group_members').select('group_id, student_id'),
          supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').eq('role', 'student').order('username'),
        ])
        const rec = (r.data as TqcExamRecipient[]) ?? []
        const mem = (m.data as GroupMember[]) ?? []
        const set = new Set<string>()
        rec.forEach((x) => {
          if (x.student_id) set.add(x.student_id)
          if (x.group_id) mem.filter((g) => g.group_id === x.group_id).forEach((g) => set.add(g.student_id))
        })
        setStudents(((s.data as StudentProfile[]) ?? []).filter((x) => set.has(x.id)))
      }
    })()
  }, [id, profile, isStaff])

  useEffect(() => {
    setCode(null)
    if (!view) return
    const r = results.find((x) => x.student_id === view.sid && x.question_id === view.qid)
    if (!r) return
    supabase.from('submissions').select('code, passed_count, total_count, created_at').eq('id', r.last_submission_id).single()
      .then(({ data }) => data && setCode({ code: data.code, passed: data.passed_count, total: data.total_count, at: data.created_at }))
  }, [view, results])

  if (exam === undefined) return <div className="center-msg">載入中…</div>
  if (!exam) return <div className="center-msg">找不到這份考試，或沒有派給你。<Link to="/tqc/exams">回考試專區</Link></div>
  const closed = examClosed(exam)
  const res = (sid: string, qid: string) => results.find((x) => x.student_id === sid && x.question_id === qid)
  const scoreOf = (sid: string) => qs.reduce((s, q) => s + Number(res(sid, q.id)?.score ?? 0), 0)

  const head = (
    <>
      <Link to="/tqc/exams" className="back">← 回考試專區</Link>
      <div className="tasks-head"><h2>📝 {exam.title}</h2></div>
      <p className="muted">
        {qs.length} 題・總分 {fmtScore(exam.total_score)} 分・{exam.due_at ? <span className={closed ? 'bad-text' : ''}>{closed ? '已截止' : '截止'}：{fmtDate(exam.due_at)}</span> : '沒有截止時間'}
        ・考試中沒有提示
      </p>
    </>
  )

  if (!isStaff) {
    const me = profile!.id
    const submitted = qs.filter((q) => res(me, q.id)).length
    const finished = qs.length > 0 && submitted === qs.length
    return (
      <div className="page tqc-exam-page">
        {head}
        {finished ? (
          <p className="exam-total exam-finished">🎉 已完成考試！得分 <strong>{fmtScore(scoreOf(me))}</strong> / {fmtScore(exam.total_score)} 分</p>
        ) : (
          <p className="exam-total">已交 {submitted}/{qs.length} 題・目前得分 <strong>{fmtScore(scoreOf(me))}</strong> / {fmtScore(exam.total_score)} 分{closed && '（考試已截止，只能查看，不能再提交）'}</p>
        )}
        <ol className="tqc-exam-qs">
          {qs.map((q) => {
            const r = res(me, q.id)
            return (
              <li key={q.id}>
                <Link to={`/tqc/exam/${exam.id}/q/${q.code}`}>
                  <code>{q.code}</code> {q.title}
                  <span className={r?.passed ? 'good-text' : r ? 'bad-text' : 'muted'}>
                    {r ? `${fmtScore(r.score)} / ${fmtScore(points[q.id])} 分・檢查點 ${r.best_passed}/${r.total}` : `還沒交（${fmtScore(points[q.id])} 分）`}
                    {r?.passed && ' ✅'}
                  </span>
                </Link>
              </li>
            )
          })}
        </ol>
      </div>
    )
  }

  const shownStudent = view && students.find((s) => s.id === view.sid)
  const shownQ = view && qs.find((q) => q.id === view.qid)
  return (
    <div className="page tqc-exam-page">
      {head}
      <p className="muted small">格子裡是得分、括號是通過的檢查點數（每題只能提交一次）。點格子可以看最後一次提交的程式碼。點題號可以預覽題目。</p>
      <div className="table-scroll">
        <table className="data-table tqc-exam-matrix">
          <thead>
            <tr>
              <th>學生</th>
              {qs.map((q, i) => <th key={q.id}><Link to={`/tqc/exam/${exam.id}/q/${q.code}`} title={q.title}>{i + 1}. {q.code}</Link><div className="small muted">{fmtScore(points[q.id])} 分</div></th>)}
              <th>得分</th>
              <th>狀態</th>
            </tr>
          </thead>
          <tbody>
            {!students.length && <tr><td colSpan={qs.length + 3} className="muted">這份考試還沒有學生。</td></tr>}
            {students.map((s) => (
              <tr key={s.id}>
                <td>{s.display_name} <span className="muted small">{s.username}</span></td>
                {qs.map((q) => {
                  const r = res(s.id, q.id)
                  const on = view?.sid === s.id && view?.qid === q.id
                  return (
                    <td key={q.id} className={`exam-cell ${r?.passed ? 'pass' : r ? 'fail' : 'none'} ${on ? 'on' : ''}`}>
                      {r ? (
                        <button className="cell-btn" onClick={() => setView(on ? null : { sid: s.id, qid: q.id })}>
                          <strong>{fmtScore(r.score)}</strong>{r.passed ? ' ✅' : <span className="small"> （{r.best_passed}/{r.total}）</span>}
                        </button>
                      ) : <span className="muted">—</span>}
                    </td>
                  )
                })}
                <td className="exam-sum"><strong>{fmtScore(scoreOf(s.id))}</strong> / {fmtScore(exam.total_score)}</td>
                <td className="small">{(() => {
                  const n = qs.filter((q) => res(s.id, q.id)).length
                  return n === qs.length && n > 0 ? <span className="good-text">✅ 已完成</span> : n ? <span className="muted">作答中 {n}/{qs.length}</span> : <span className="muted">未開始</span>
                })()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {view && (
        <section className="card exam-code">
          <h3>{shownStudent?.display_name}・{shownQ?.code} {shownQ?.title}</h3>
          {!code ? <p className="muted">載入中…</p> : (
            <>
              <p className="small muted">最後一次提交：{fmtDate(code.at)}・測資 {code.passed}/{code.total}</p>
              <pre className="code-view">{code.code}</pre>
            </>
          )}
        </section>
      )}
    </div>
  )
}
