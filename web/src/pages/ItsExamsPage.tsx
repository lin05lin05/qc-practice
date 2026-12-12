import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import { scoreTone, type ItsAttempt, type ItsExam } from '../lib/its'
import Mascot from '../components/Mascot'

// 模擬試題列表：單元混合、有時間限制
export default function ItsExamsPage() {
  const { profile } = useAuth()
  const isStudent = profile?.role === 'student'
  const [exams, setExams] = useState<ItsExam[] | null>(null)
  const [counts, setCounts] = useState<Map<string, number>>(new Map())
  const [attempts, setAttempts] = useState<ItsAttempt[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([
      supabase.from('its_exams').select('*').order('sort_order'),
      supabase.from('its_exam_items').select('exam_id'),
      isStudent && profile
        ? supabase.from('its_attempts').select('*').eq('student_id', profile.id).eq('mode', 'exam').order('created_at', { ascending: false })
        : Promise.resolve({ data: [], error: null }),
    ]).then(([e, i, a]) => {
      const err = e.error || i.error || a.error
      if (err) setError(errText(err))
      setExams(((e.data as ItsExam[]) ?? []).filter((x) => x.is_published || !isStudent))
      const m = new Map<string, number>()
      ;((i.data as { exam_id: string }[]) ?? []).forEach((r) => m.set(r.exam_id, (m.get(r.exam_id) ?? 0) + 1))
      setCounts(m)
      setAttempts((a.data as ItsAttempt[]) ?? [])
    })
  }, [isStudent, profile])

  if (error) return <div className="center-msg error">{error}</div>
  if (!exams) return <div className="center-msg">載入中…</div>
  return (
    <div className="page">
      <div className="its-hero card">
        <Mascot size={84} mood="happy" />
        <div>
          <h2>ITS 模擬試題</h2>
          <p className="muted">包含 ITS 模擬試題與 MTA 模擬題（模擬題 1、2 與各單元卷）。ITS 模擬試題有倒數計時，時間到會自動交卷；MTA 模擬題不限時。交卷後一樣有解答與解析，答錯的題目會進錯題本。</p>
          {!isStudent && <p className="warn-text small">老師／管理員是預覽模式，不會留下紀錄。</p>}
        </div>
      </div>
      {!exams.length && <div className="card muted">{isStudent ? '老師還沒有指派模擬試題，等老師指派後就會出現在這裡。' : '還沒有模擬試題，請管理員到「匯入題庫」重新載入 ITS 題庫。'}</div>}
      <div className="its-grid">
        {exams.map((x) => {
          const mine = attempts.filter((a) => a.exam_id === x.id)
          const best = mine.reduce<ItsAttempt | null>((b, a) => (!b || a.score / a.total > b.score / b.total ? a : b), null)
          return (
            <div key={x.id} className={`card its-sec ${best ? `tone-${scoreTone(best.score, best.total)}` : ''}`}>
              <div className="its-sec-code">{x.code}{!x.is_published && <span className="status">未開放</span>}</div>
              <div className="its-sec-title">{x.title}</div>
              <div className="muted small">{counts.get(x.id) ?? 0} 題 ・ {x.time_limit_min > 0 ? `${x.time_limit_min} 分鐘` : '不限時'}</div>
              {best && <div className="small">最佳 <b>{best.score}/{best.total}</b> ・ 做過 {mine.length} 次 ・ 最近 {fmtDate(mine[0].created_at)}</div>}
              <div className="its-sec-actions">
                <Link className="btn small primary" to={`/its/m/${x.code}`}>{!isStudent ? '預覽' : best ? '再挑戰' : '開始作答'}</Link>
                {best && <Link className="btn small" to={`/its/a/${mine[0].id}`}>看上次詳解</Link>}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
