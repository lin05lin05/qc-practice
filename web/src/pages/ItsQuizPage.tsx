import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText } from '../lib/format'
import { sameSet, scoreTone, sortQuestions, type ItsAnswer, type ItsExam, type ItsQuestion, type ItsResult, type ItsSection } from '../lib/its'
import ItsQuestionCard from '../components/ItsQuestionCard'
import ItsResultBanner from '../components/ItsResultBanner'
import Mascot from '../components/Mascot'

// 作答頁：一小節、錯題本或模擬試題，全部題目一次作答、一次送出
export default function ItsQuizPage({ retry = false, exam = false }: { retry?: boolean; exam?: boolean }) {
  const { code } = useParams()
  const [params] = useSearchParams()
  const retrySection = params.get('section')
  const { profile } = useAuth()
  const isStudent = profile?.role === 'student'
  const [section, setSection] = useState<ItsSection | null>(null)
  const [questions, setQuestions] = useState<ItsQuestion[] | null>(null)
  const [chosen, setChosen] = useState<Record<string, number[]>>({})
  const [results, setResults] = useState<Record<string, ItsResult> | null>(null)
  const [score, setScore] = useState<{ score: number; total: number } | null>(null)
  const [onlyWrong, setOnlyWrong] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [round, setRound] = useState(0) // 再做一次時重新載入
  const [examInfo, setExamInfo] = useState<ItsExam | null>(null)
  const [deadline, setDeadline] = useState<number | null>(null)
  const [now, setNow] = useState(Date.now())
  const submittingRef = useRef(false)

  useEffect(() => {
    let alive = true
    setQuestions(null)
    setResults(null)
    setScore(null)
    setChosen({})
    setOnlyWrong(false)
    ;(async () => {
      const { data: secs, error: e1 } = await supabase.from('its_sections').select('*').order('sort_order')
      if (e1) return setError(errText(e1))
      const sections = (secs as ItsSection[]) ?? []
      let list: ItsQuestion[] = []
      if (exam) {
        const { data: ex } = await supabase.from('its_exams').select('*').eq('code', code).maybeSingle()
        if (!ex) return setError('找不到這份模擬試題')
        const { data: items } = await supabase.from('its_exam_items').select('question_id, sort_order').eq('exam_id', (ex as ItsExam).id).order('sort_order')
        const order = ((items ?? []) as { question_id: string; sort_order: number }[]).map((i) => i.question_id)
        const { data } = order.length ? await supabase.from('its_questions').select('*').in('id', order).eq('is_published', true) : { data: [] }
        if (!alive) return
        const byId = new Map(((data as ItsQuestion[]) ?? []).map((q) => [q.id, q]))
        setExamInfo(ex as ItsExam)
        setSection(null)
        setQuestions(order.map((id) => byId.get(id)).filter((q): q is ItsQuestion => !!q))
        // time_limit_min 為 0 代表不限時
        if ((ex as ItsExam).time_limit_min > 0) setDeadline(Date.now() + (ex as ItsExam).time_limit_min * 60_000)
        submittingRef.current = false
        return
      }
      const sec = sections.find((s) => s.code === (retry ? retrySection : code)) ?? null
      if (!retry && !sec) return setError('找不到這個小節')
      if (retry) {
        const { data: st } = await supabase.from('its_question_state').select('question_id').eq('student_id', profile!.id).eq('last_correct', false)
        const ids = (st ?? []).map((r) => r.question_id as string)
        if (ids.length) {
          let qq = supabase.from('its_questions').select('*').in('id', ids).eq('is_published', true)
          if (sec) qq = qq.eq('section_id', sec.id)
          const { data } = await qq
          list = (data as ItsQuestion[]) ?? []
        }
      } else if (isStudent && !(await supabase.from('its_assignments').select('id').eq('section_id', sec!.id)).data?.length) {
        // 學生只能做老師指派的小節
        list = []
      } else {
        const { data, error: e2 } = await supabase.from('its_questions').select('*').eq('section_id', sec!.id).eq('is_published', true).eq('exam_only', false).order('sort_order')
        if (e2) return setError(errText(e2))
        list = (data as ItsQuestion[]) ?? []
      }
      if (!alive) return
      setSection(sec)
      setQuestions(sortQuestions(list, sections))
    })()
    return () => { alive = false }
  }, [code, retry, exam, retrySection, profile, round, isStudent])

  const answeredCount = useMemo(() => Object.values(chosen).filter((v) => v.length).length, [chosen])

  const submit = useCallback(async (auto = false) => {
    if (!questions || submittingRef.current) return
    const missing = questions.length - answeredCount
    if (!auto && missing > 0 && !confirm(`還有 ${missing} 題沒作答，沒作答的會算錯。確定要送出嗎？`)) return
    submittingRef.current = true
    setBusy(true)
    setError(null)
    const payload: Record<string, number[]> = {}
    questions.forEach((q) => { payload[q.id] = chosen[q.id] ?? [] })
    try {
      let res: ItsResult[]
      if (isStudent) {
        const { data, error } = await supabase.rpc('its_submit', {
          p_section_id: exam ? null : section?.id ?? null, p_mode: exam ? 'exam' : retry ? 'retry' : 'normal', p_answers: payload,
          p_exam_id: exam ? examInfo?.id ?? null : null,
        })
        if (error) throw error
        res = (data as { results: ItsResult[] }).results
      } else {
        // 老師預覽：直接讀答案在瀏覽器批改，不留紀錄
        const { data, error } = await supabase.from('its_answers').select('*').in('question_id', questions.map((q) => q.id))
        if (error) throw error
        const ans = new Map(((data as ItsAnswer[]) ?? []).map((a) => [a.question_id, a]))
        res = questions.map((q) => {
          const a = ans.get(q.id)
          const c = payload[q.id]
          return { question_id: q.id, chosen: c, answer: a?.answer ?? [], explanation: a?.explanation ?? '', correct: !!a && sameSet(c, a.answer) }
        })
      }
      const map: Record<string, ItsResult> = {}
      res.forEach((r) => { map[r.question_id] = r })
      setResults(map)
      setScore({ score: res.filter((r) => r.correct).length, total: res.length })
      setDeadline(null)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (e) {
      submittingRef.current = false
      setError(errText(e as { message?: string }))
    } finally {
      setBusy(false)
    }
  }, [questions, answeredCount, chosen, isStudent, exam, examInfo, section, retry])

  // 模擬試題倒數計時，時間到自動交卷
  useEffect(() => {
    if (!deadline || results) return
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [deadline, results])
  const left = deadline ? Math.max(0, deadline - now) : null
  useEffect(() => {
    if (left === 0 && !results) submit(true)
  }, [left, results, submit])

  if (error && !questions) return <div className="center-msg error">{error}</div>
  if (!questions) return <div className="center-msg">載入題目中…</div>
  if (exam && !examInfo) return <div className="center-msg">載入題目中…</div>

  const title = exam ? `📝 ${examInfo!.title}` : retry ? `📕 錯題再考${section ? `：${section.code} ${section.title}` : '（全部小節）'}` : `${section!.code} ${section!.title}`
  const backTo = exam ? '/its/exams' : '/its'
  const backLabel = exam ? '回模擬試題' : '回 ITS 觀念挑戰題'

  if (!questions.length)
    return (
      <div className="page narrow">
        <Link className="back" to={backTo}>← {backLabel}</Link>
        <div className="card empty-state">
          <Mascot size={90} mood="happy" />
          <p>{retry ? '錯題本是空的，全部都答對了！🎉' : isStudent ? '這個小節沒有指派給你（或還沒有題目）。' : '這個小節還沒有題目。'}</p>
        </div>
      </div>
    )

  const shown = results && onlyWrong ? questions.filter((q) => !results[q.id]?.correct) : questions
  const wrongCount = results ? questions.filter((q) => !results[q.id]?.correct).length : 0

  return (
    <div className="page narrow its-quiz">
      <Link className="back" to={backTo}>← {backLabel}</Link>
      <div className="tasks-head">
        <h2>{title}</h2>
        {!results && <span className="muted">已作答 {answeredCount} / {questions.length}</span>}
        {!results && left !== null && (
          <span className={`its-timer ${left < 5 * 60_000 ? 'hurry' : ''}`}>⏱ {String(Math.floor(left / 60000)).padStart(2, '0')}:{String(Math.floor((left % 60000) / 1000)).padStart(2, '0')}</span>
        )}
      </div>
      {!isStudent && !results && <p className="warn-text small">預覽模式：送出後會顯示解析，但不會記錄。</p>}

      {results && score && (
        <ItsResultBanner score={score.score} total={score.total} tone={scoreTone(score.score, score.total)}>
          <div className="inline-form">
            {wrongCount > 0 && (
              <label className="check"><input type="checkbox" checked={onlyWrong} onChange={(e) => setOnlyWrong(e.target.checked)} /> 只看答錯的（{wrongCount}）</label>
            )}
            <button className="btn" onClick={() => setRound(round + 1)}>🔁 {exam ? '這份再考一次' : retry ? '再考一次錯題' : '整節再做一次'}</button>
            {isStudent && wrongCount > 0 && !retry && section && (
              <Link className="btn primary" to={`/its/retry?section=${section.code}`}>📕 這節錯題再考</Link>
            )}
            {isStudent && wrongCount > 0 && exam && <Link className="btn primary" to="/its/retry">📕 錯題再考</Link>}
            <Link className="btn" to={backTo}>{backLabel}</Link>
          </div>
        </ItsResultBanner>
      )}

      {shown.map((q) => {
        const r = results?.[q.id]
        return (
          <ItsQuestionCard
            key={q.id}
            q={q}
            index={questions.indexOf(q) + 1}
            chosen={r ? r.chosen : chosen[q.id] ?? []}
            onChange={results ? undefined : (v) => setChosen({ ...chosen, [q.id]: v })}
            answer={r?.answer}
            explanation={r?.explanation}
            correct={r?.correct}
          />
        )
      })}

      {error && <p className="error">{error}</p>}
      {!results && (
        <div className="save-bar">
          {left !== null && <span className={`its-timer ${left < 5 * 60_000 ? 'hurry' : ''}`}>⏱ 剩 {String(Math.floor(left / 60000)).padStart(2, '0')}:{String(Math.floor((left % 60000) / 1000)).padStart(2, '0')}</span>}
          <span className="muted small">{answeredCount < questions.length ? `還有 ${questions.length - answeredCount} 題沒作答　` : '全部作答完成！　'}</span>
          <button className="btn primary" onClick={() => submit()} disabled={busy}>{busy ? '批改中…' : '📮 全部送出'}</button>
        </div>
      )}
    </div>
  )
}
