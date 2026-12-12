import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link, useParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { errText, fmtDate } from '../lib/format'
import {
  HARDCODE_LABEL, type Profile, type Question, type QuestionProgress, type ReviewStatus, type Solution,
  type Submission, type TestCase, type Unit,
} from '../lib/types'
import { runner, type RunResult } from '../runner/runnerClient'
import { outputsMatch } from '../runner/compare'
import DiffView from '../components/DiffView'
import StatusBadge from '../components/StatusBadge'

// 老師批改：看學生每次提交的程式碼與測資結果、對照參考解答、重新驗證、給「通過／需修改」與評語
export default function ReviewPage() {
  const { studentId = '', code = '' } = useParams()
  const [student, setStudent] = useState<Profile | null>(null)
  const [question, setQuestion] = useState<Question | null>(null)
  const [unit, setUnit] = useState<Unit | null>(null)
  const [cases, setCases] = useState<TestCase[]>([])
  const [solution, setSolution] = useState<Solution | null>(null)
  const [subs, setSubs] = useState<Submission[]>([])
  const [progress, setProgress] = useState<QuestionProgress | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [openCase, setOpenCase] = useState<string | null>(null)
  const [showSolution, setShowSolution] = useState(true)
  const [rerun, setRerun] = useState<{ subId: string; results: RunResult[] } | null>(null)
  const [rerunning, setRerunning] = useState(false)
  const [review, setReview] = useState<ReviewStatus>('approved')
  const [comment, setComment] = useState('')
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const [loaded, setLoaded] = useState(false)

  const loadProgress = useCallback(async (qid: string) => {
    const { data } = await supabase.from('question_progress').select('*').eq('student_id', studentId).eq('question_id', qid).maybeSingle()
    const p = data as QuestionProgress | null
    setProgress(p)
    if (p && p.review !== 'unreviewed') setReview(p.review)
    setComment(p?.teacher_comment ?? '')
  }, [studentId])

  useEffect(() => {
    ;(async () => {
      const [s, q] = await Promise.all([
        supabase.from('profiles').select('id, username, display_name, role').eq('id', studentId).maybeSingle(),
        supabase.from('questions').select('*').eq('code', code).maybeSingle(),
      ])
      setStudent(s.data as Profile)
      const qq = q.data as Question | null
      setQuestion(qq)
      if (!qq) return setLoaded(true)
      const [u, t, sol, sb] = await Promise.all([
        supabase.from('units').select('*').eq('id', qq.unit_id).single(),
        supabase.from('test_cases').select('*').eq('question_id', qq.id).order('is_sample', { ascending: false }).order('sort_order'),
        supabase.from('question_solutions').select('*').eq('question_id', qq.id).maybeSingle(),
        supabase.from('submissions').select('*').eq('student_id', studentId).eq('question_id', qq.id).order('created_at', { ascending: false }),
      ])
      setUnit(u.data as Unit)
      setCases((t.data as TestCase[]) ?? [])
      setSolution(sol.data as Solution | null)
      const list = (sb.data as Submission[]) ?? []
      setSubs(list)
      setSelected(list[0]?.id ?? null)
      await loadProgress(qq.id)
      setLoaded(true)
    })()
  }, [studentId, code, loadProgress])

  const sub = subs.find((s) => s.id === selected) ?? null

  const doRerun = async () => {
    if (!sub || !question) return
    setRerunning(true)
    const results = await runner.run(
      sub.code,
      question.io_mode,
      cases.map((c) => ({ input: c.input, filesBefore: c.files_before, filesAfter: Object.keys(c.files_after ?? {}) })),
    )
    setRerun({ subId: sub.id, results })
    setRerunning(false)
  }

  const save = async () => {
    if (!question) return
    setSaving(true)
    setMsg(null)
    const { error } = await supabase.rpc('review_question', {
      p_student_id: studentId, p_question_id: question.id, p_review: review, p_comment: comment,
    })
    setSaving(false)
    if (error) return setMsg({ ok: false, text: errText(error) })
    setMsg({ ok: true, text: review === 'approved' ? '已批改：通過' : '已批改：需修改（學生會看到評語，這題回到進行中）' })
    loadProgress(question.id)
  }

  if (!loaded) return <div className="center-msg">載入中…</div>
  if (!question || !student) return <div className="center-msg">找不到這位學生或題目。<Link to="/stats?tab=review">回批改清單</Link></div>

  const rerunFor = rerun && sub && rerun.subId === sub.id ? rerun.results : null
  const rerunPassed = rerunFor ? cases.filter((c, i) => passed(c, rerunFor[i])).length : 0
  let sampleNo = 0
  let hiddenNo = 0

  return (
    <div className="page">
      <a className="back" href="#" onClick={(e) => { e.preventDefault(); if (window.history.length > 1) window.history.back(); else window.location.hash = '#/stats?tab=review' }}>← 返回</a>
      <div className="review-top">
        <h2>{student.display_name} <span className="muted small">{student.username}</span></h2>
        <span className="unit-code">{unit?.code}</span>
        <span><span className="q-code">{question.code}</span> {question.title}</span>
        {progress && <StatusBadge status={progress.status} review={progress.review} />}
      </div>

      {!subs.length ? (
        <div className="card muted">這位學生還沒有提交這一題。{progress?.status === 'in_progress' && '（有存草稿，但尚未提交）'}</div>
      ) : (
        <>
          <section className="card">
            <h3 style={{ marginTop: 0 }}>提交紀錄（{subs.length} 次）</h3>
            <div className="sub-list">
              {subs.map((s, i) => (
                <button key={s.id} className={`sub-btn ${s.id === selected ? 'on' : ''}`} onClick={() => { setSelected(s.id); setOpenCase(null) }}>
                  第 {subs.length - i} 次 · {fmtDate(s.created_at)} ·{' '}
                  <span className={s.io_passed ? 'ok-text' : 'bad-text'}>{s.passed_count}/{s.total_count}</span>
                  {s.hardcode_flags.length > 0 && <span className="flag-chip">⚠</span>}
                </button>
              ))}
            </div>
          </section>

          {sub && (
            <div className="review-grid">
              <section className="card">
                <h3 style={{ marginTop: 0 }}>學生程式碼</h3>
                {sub.hardcode_flags.map((f) => <p key={f} className="small warn-text">⚠ 系統提醒：{HARDCODE_LABEL[f] ?? f}</p>)}
                <CodeView code={sub.code} />
                <h3>測資結果</h3>
                <table className="data-table">
                  <tbody>
                    {cases.map((c, i) => {
                      const r = sub.results.find((x) => x.test_case_id === c.id)
                      const label = c.is_sample ? `範例 ${++sampleNo}` : `隱藏 ${++hiddenNo}`
                      const re = rerunFor?.[i]
                      const isOpen = openCase === c.id
                      return (
                        <FragmentRow key={c.id}>
                          <tr className="clickable" onClick={() => setOpenCase(isOpen ? null : c.id)}>
                            <td>{isOpen ? '▾' : '▸'} {label}</td>
                            <td>{r ? (r.passed ? '✅ 一致' : `❌ ${r.error_type || '不一致'}`) : '—'}</td>
                            <td className="muted small">{rerunFor ? (passed(c, re) ? '重新驗證 ✅' : '重新驗證 ❌') : ''}</td>
                          </tr>
                          {isOpen && (
                            <tr>
                              <td colSpan={3}>
                                <div className="io-label">輸入</div>
                                <pre className="io">{c.input || '（無）'}</pre>
                                {r?.stderr && <pre className="io err">{r.stderr}</pre>}
                                <DiffView actual={r?.actual_output ?? ''} expected={c.expected_output} mode={c.compare} />
                              </td>
                            </tr>
                          )}
                        </FragmentRow>
                      )
                    })}
                  </tbody>
                </table>
                <div className="inline-form">
                  <button className="btn" onClick={doRerun} disabled={rerunning}>{rerunning ? '執行中…' : '↻ 在我的瀏覽器重新驗證'}</button>
                  {rerunFor && <span className={rerunPassed === cases.length ? 'ok-text' : 'bad-text'}>重新驗證：{rerunPassed} / {cases.length} 通過</span>}
                </div>
              </section>

              <div>
                {solution && (
                  <section className="card solution-card">
                    <button className="unit-head" onClick={() => setShowSolution(!showSolution)} style={{ padding: 0 }}>
                      <strong>參考解答</strong>
                      <span className="chev">{showSolution ? '▾' : '▸'}</span>
                    </button>
                    {showSolution && (
                      <>
                        <p className="solution-note">⚠ 此解答僅為其中一種解題方式，供參考；學生寫法不同不代表錯誤。</p>
                        {solution.note.split('\n').slice(1).map((l, i) => <p key={i} className="solution-extra">{l}</p>)}
                        <CodeView code={solution.code} />
                      </>
                    )}
                  </section>
                )}

                <section className="card review-form">
                  <h3 style={{ marginTop: 0 }}>批改</h3>
                  {progress?.reviewed_at && (
                    <p className="muted small">上次批改：{fmtDate(progress.reviewed_at)}（{progress.review === 'approved' ? '通過' : progress.review === 'needs_revision' ? '需修改' : '學生已重新提交，待批改'}）</p>
                  )}
                  <label className="radio"><input type="radio" checked={review === 'approved'} onChange={() => setReview('approved')} /> 通過</label>
                  <label className="radio"><input type="radio" checked={review === 'needs_revision'} onChange={() => setReview('needs_revision')} /> 需修改</label>
                  <textarea placeholder="評語（選填），例如：第 5 行把答案寫死了，請改成用輸入計算" value={comment} onChange={(e) => setComment(e.target.value)} />
                  {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
                  <button className="btn primary" onClick={save} disabled={saving}>{saving ? '儲存中…' : '儲存批改'}</button>
                </section>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}

function FragmentRow({ children }: { children: ReactNode }) {
  return <>{children}</>
}

function CodeView({ code }: { code: string }) {
  const lines = code.replace(/\n$/, '').split('\n')
  return (
    <pre className="code-view">
      {lines.map((l, i) => (
        <div key={i} className="ln-row">
          <span className="ln-no">{i + 1}</span>
          <span className="ln-src">{l || ' '}</span>
        </div>
      ))}
    </pre>
  )
}

function passed(c: TestCase, r: RunResult | undefined) {
  if (!r || r.error_type) return false
  if (!outputsMatch(r.stdout, c.expected_output, c.compare)) return false
  for (const [name, exp] of Object.entries(c.files_after ?? {})) {
    if (!outputsMatch(r.files?.[name] ?? '', exp ?? '', 'normalized')) return false
  }
  return true
}
