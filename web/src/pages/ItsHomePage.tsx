import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import { ATTEMPT_KIND, attemptWhere, pctText, scoreTone, type ItsAttempt, type ItsExam, type ItsSection, type ItsState } from '../lib/its'
import Mascot from '../components/Mascot'
import ItsAssignedList from '../components/ItsAssignedList'

// ITS 觀念挑戰題：依考照單元列出小節（一小節 = 一串糰子），學生可練習、看紀錄、錯題再考
export default function ItsHomePage() {
  const { profile } = useAuth()
  const isStudent = profile?.role === 'student'
  const [sections, setSections] = useState<ItsSection[] | null>(null)
  const [qs, setQs] = useState<{ id: string; section_id: string; exam_only: boolean }[]>([])
  const [attempts, setAttempts] = useState<ItsAttempt[]>([])
  const [state, setState] = useState<ItsState[]>([])
  const [error, setError] = useState<string | null>(null)
  const [showHistory, setShowHistory] = useState(false)
  const [exams, setExams] = useState<ItsExam[]>([])

  useEffect(() => {
    const jobs = [
      supabase.from('its_sections').select('*').order('sort_order'),
      supabase.from('its_questions').select('id, section_id, exam_only').eq('is_published', true),
      supabase.from('its_exams').select('*'),
    ]
    if (isStudent && profile) {
      jobs.push(supabase.from('its_attempts').select('*').eq('student_id', profile.id).order('created_at', { ascending: false }))
      jobs.push(supabase.from('its_question_state').select('*').eq('student_id', profile.id))
      jobs.push(supabase.from('its_assignments').select('section_id'))
    }
    Promise.all(jobs).then((r) => {
      const err = r.find((x) => x.error)?.error
      if (err) setError(errText(err))
      // 學生只看得到老師指派的小節
      const assigned = new Set(((r[5]?.data as { section_id: string | null }[]) ?? []).map((a) => a.section_id))
      setSections(((r[0].data as ItsSection[]) ?? []).filter((s) => !isStudent || (s.is_published && assigned.has(s.id))))
      setQs((r[1].data as { id: string; section_id: string; exam_only: boolean }[]) ?? [])
      setExams((r[2].data as ItsExam[]) ?? [])
      if (isStudent) {
        setAttempts((r[3]?.data as ItsAttempt[]) ?? [])
        setState((r[4]?.data as ItsState[]) ?? [])
      }
    })
  }, [isStudent, profile])

  const info = useMemo(() => {
    const qSection = new Map(qs.map((q) => [q.id, q.section_id]))
    const count = new Map<string, number>()
    qs.forEach((q) => !q.exam_only && count.set(q.section_id, (count.get(q.section_id) ?? 0) + 1))
    const wrong = new Map<string, number>()
    const wrongIds = state.filter((s) => !s.last_correct && qSection.has(s.question_id))
    wrongIds.forEach((s) => {
      const sid = qSection.get(s.question_id)!
      wrong.set(sid, (wrong.get(sid) ?? 0) + 1)
    })
    const best = new Map<string, ItsAttempt>()
    const latest = new Map<string, ItsAttempt>()
    const tries = new Map<string, number>()
    for (const a of attempts) {
      if (!a.section_id || a.mode !== 'normal') continue
      tries.set(a.section_id, (tries.get(a.section_id) ?? 0) + 1)
      if (!latest.has(a.section_id)) latest.set(a.section_id, a)
      const b = best.get(a.section_id)
      if (!b || a.score / a.total > b.score / b.total) best.set(a.section_id, a)
    }
    const answered = new Set(state.map((s) => s.question_id))
    const right = state.filter((s) => s.last_correct).length
    return { count, wrong, best, latest, tries, wrongTotal: wrongIds.length, answered: answered.size, right }
  }, [qs, state, attempts])

  if (error) return <div className="center-msg error">{error}</div>
  if (!sections) return <div className="center-msg">載入中…</div>

  const domains = [...new Set(sections.map((s) => s.domain_no))].sort((a, b) => a - b)

  return (
    <div className="page its-home">
      <div className="its-hero card">
        <Mascot size={92} mood={info.wrongTotal ? 'think' : 'happy'} />
        <div>
          <h2>ITS 觀念挑戰題</h2>
          <p className="muted">老師指派的小節會列在下面，每個小節 6～9 題，全部選完一次送出，馬上看到解答和解析。答錯的題目會收進「錯題本」，可以再考一次；想測實力可以挑戰「模擬試題」。</p>
          {!isStudent && <p className="warn-text small">老師／管理員是預覽模式：可以作答看解析，但不會留下紀錄。</p>}
          {profile?.role === 'admin' && <p className="small"><Link className="btn small" to="/admin/its">✏️ 修改題目／上下架</Link></p>}
        </div>
        {isStudent && (
          <div className="its-hero-stats">
            <div><b>{info.answered}</b><span>題做過</span></div>
            <div><b>{info.answered ? pctText(info.right, info.answered) : '—'}</b><span>目前答對率</span></div>
            <div className={info.wrongTotal ? 'bad' : ''}><b>{info.wrongTotal}</b><span>題在錯題本</span></div>
          </div>
        )}
      </div>

      {isStudent && <ItsAssignedList attempts={attempts} sections={sections} />}

      {isStudent && info.wrongTotal > 0 && (
        <div className="card its-retry-all">
          <span>📕 錯題本裡有 <b>{info.wrongTotal}</b> 題還沒答對</span>
          <Link className="btn primary" to="/its/retry">全部錯題再考一次</Link>
        </div>
      )}

      {!sections.length && <div className="card empty-state"><Mascot size={72} /><p className="muted">{isStudent ? '老師還沒有指派 ITS 單元練習，等老師指派後就會出現在這裡。' : '還沒有 ITS 題目，請管理員到「匯入題庫」載入。'}</p></div>}

      {domains.map((d) => {
        const list = sections.filter((s) => s.domain_no === d)
        return (
          <section key={d} className="its-domain">
            <h3><span className="its-domain-no">單元 {d}</span> {list[0].domain_title}</h3>
            <div className="its-grid">
              {list.map((s) => {
                const n = info.count.get(s.id) ?? 0
                const best = info.best.get(s.id)
                const w = info.wrong.get(s.id) ?? 0
                return (
                  <div key={s.id} className={`card its-sec ${best ? `tone-${scoreTone(best.score, best.total)}` : ''}`}>
                    <div className="its-sec-code">{s.code}{!s.is_published && <span className="status">未開放</span>}</div>
                    <div className="its-sec-title">{s.title}</div>
                    <div className="muted small">{n} 題{isStudent && info.tries.get(s.id) ? ` ・ 做過 ${info.tries.get(s.id)} 次` : ''}</div>
                    {isStudent && best && (
                      <div className="small">最佳 <b>{best.score}/{best.total}</b>　最近 {info.latest.get(s.id)!.score}/{info.latest.get(s.id)!.total}</div>
                    )}
                    <div className="its-sec-actions">
                      <Link className="btn small primary" to={`/its/s/${s.code}`}>{!isStudent ? '預覽' : best ? '再挑戰' : '開始'}</Link>
                      {isStudent && w > 0 && <Link className="btn small" to={`/its/retry?section=${s.code}`}>錯題再考（{w}）</Link>}
                    </div>
                  </div>
                )
              })}
            </div>
          </section>
        )
      })}

      {isStudent && attempts.length > 0 && (
        <section className="card">
          <button className="link-btn" onClick={() => setShowHistory(!showHistory)}>{showHistory ? '▾' : '▸'} 我的作答紀錄（{attempts.length}）</button>
          {showHistory && (
            <table className="data-table">
              <thead><tr><th>時間</th><th>範圍</th><th>類型</th><th>得分</th><th></th></tr></thead>
              <tbody>
                {attempts.map((a) => (
                  <tr key={a.id}>
                    <td className="muted small">{fmtDate(a.created_at)}</td>
                    <td>{attemptWhere(a, sections, exams)}</td>
                    <td>{a.mode === 'normal' ? '練習' : <span className={`status ${a.mode === 'exam' ? 'rs-resolved' : 'rs-in_progress'}`}>{ATTEMPT_KIND[a.mode]}</span>}</td>
                    <td><b>{a.score}</b> / {a.total}</td>
                    <td className="right"><Link className="link-btn" to={`/its/a/${a.id}`}>看詳解</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      )}
    </div>
  )
}
