import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import { scoreTone, sortQuestions, type ItsAttempt, type ItsQuestion, type ItsSection } from '../lib/its'
import ItsQuestionCard from '../components/ItsQuestionCard'
import ItsResultBanner from '../components/ItsResultBanner'

// 看某一次作答的詳解（學生本人或老師）
export default function ItsAttemptPage() {
  const { id } = useParams()
  const { profile } = useAuth()
  const isStudent = profile?.role === 'student'
  const [data, setData] = useState<{
    attempt: ItsAttempt; answers: Record<string, { answer: number[]; explanation: string }>
    questions: ItsQuestion[]; sections: ItsSection[]; student: { display_name: string; username: string } | null
  } | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [onlyWrong, setOnlyWrong] = useState(false)

  useEffect(() => {
    ;(async () => {
      const { data: d, error } = await supabase.rpc('its_attempt_detail', { p_attempt_id: id })
      if (error) return setError(errText(error))
      const detail = d as { attempt: ItsAttempt; answers: Record<string, { answer: number[]; explanation: string }> }
      const [q, s, p] = await Promise.all([
        supabase.from('its_questions').select('*').in('id', detail.attempt.question_ids),
        supabase.from('its_sections').select('*').order('sort_order'),
        supabase.from('profiles').select('display_name, username').eq('id', detail.attempt.student_id).maybeSingle(),
      ])
      const sections = (s.data as ItsSection[]) ?? []
      setData({ ...detail, questions: sortQuestions((q.data as ItsQuestion[]) ?? [], sections), sections, student: p.data })
    })()
  }, [id])

  if (error) return <div className="center-msg error">{error}</div>
  if (!data) return <div className="center-msg">載入中…</div>
  const { attempt, answers, questions, sections, student } = data
  const sec = sections.find((s) => s.id === attempt.section_id)
  const correctSet = new Set(attempt.correct_ids)
  const shown = onlyWrong ? questions.filter((q) => !correctSet.has(q.id)) : questions
  const wrong = questions.length - questions.filter((q) => correctSet.has(q.id)).length

  return (
    <div className="page narrow its-quiz">
      <Link className="back" to={isStudent ? '/its' : '/its/results'}>← {isStudent ? '回糰子鋪' : '回 ITS 成績'}</Link>
      <h2>{attempt.mode === 'retry' ? '📕 錯題再考' : '🍡 練習'}：{sec ? `${sec.code} ${sec.title}` : '跨小節'}</h2>
      <p className="muted">{!isStudent && student ? `${student.display_name}（${student.username}）・ ` : ''}{fmtDate(attempt.created_at)}</p>
      <ItsResultBanner score={attempt.score} total={attempt.total} tone={scoreTone(attempt.score, attempt.total)}
        title={isStudent ? undefined : `${student?.display_name ?? '學生'} 的作答`}>
        <div className="inline-form">
          {wrong > 0 && <label className="check"><input type="checkbox" checked={onlyWrong} onChange={(e) => setOnlyWrong(e.target.checked)} /> 只看答錯的（{wrong}）</label>}
          {isStudent && sec && <Link className="btn" to={`/its/s/${sec.code}`}>🔁 再做一次</Link>}
          {isStudent && wrong > 0 && <Link className="btn primary" to={`/its/retry${sec ? `?section=${sec.code}` : ''}`}>📕 錯題再考</Link>}
        </div>
      </ItsResultBanner>
      {shown.map((q) => {
        const a = answers[q.id]
        const chosen = attempt.answers[q.id] ?? []
        return (
          <ItsQuestionCard key={q.id} q={q} index={questions.indexOf(q) + 1} chosen={chosen}
            answer={a?.answer ?? []} explanation={a?.explanation}
            correct={correctSet.has(q.id)} />
        )
      })}
    </div>
  )
}
