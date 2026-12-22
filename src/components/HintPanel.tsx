import { useState } from 'react'
import { supabase } from '../lib/supabase'
import type { QuestionHint } from '../lib/types'
import { Inline } from './ItsQuestionCard'

// 解題提示：一次打開一個（提示一 → 提示二），學生打開時會記錄
export default function HintPanel({ questionId, hints, initial = 0, record }: {
  questionId: string; hints: QuestionHint[]; initial?: number; record: boolean
}) {
  const [shown, setShown] = useState(initial)
  // 提示區可以整個關起來（記在瀏覽器，下一題也維持關閉），想看再打開
  const [closed, setClosedState] = useState(() => {
    try { return localStorage.getItem('tqc-hint-closed') === '1' } catch { return false }
  })
  const setClosed = (v: boolean) => {
    setClosedState(v)
    try { localStorage.setItem('tqc-hint-closed', v ? '1' : '0') } catch { /* 無痕模式 */ }
  }
  if (!hints?.length) return null
  // 每一個提示可以各自關起來（只是收起來，標題還在，按一下可以再打開）
  const [folded, setFolded] = useState<Set<number>>(new Set())
  const fold = (i: number) => setFolded((f) => {
    const n = new Set(f)
    if (n.has(i)) n.delete(i)
    else n.add(i)
    return n
  })
  const open = (n: number) => {
    setShown(n)
    setClosed(false)
    if (record) supabase.rpc('use_hint', { p_question_id: questionId, p_level: n }).then(() => {})
  }
  if (closed)
    return (
      <div className="hint-closed">
        <button className="btn small" onClick={() => setClosed(false)}>💡 打開提示{shown > 0 ? `（已看 ${shown} 個）` : ''}</button>
      </div>
    )
  return (
    <div className="hint-panel">
      <div className="hint-head">
        <strong>💡 卡住了嗎？</strong>
        <span className="muted small">先自己想一想，真的卡住再一步一步打開提示。</span>
        <button className="btn small hint-toggle" onClick={() => setClosed(true)} title="把提示區關起來">✕ 關閉提示</button>
      </div>
      {hints.slice(0, shown).map((h, i) => (
        <div key={i} className={`hint-card ${folded.has(i) ? 'folded' : ''}`}>
          <div className="hint-title">
            <span>{h.title}</span>
            <button className="btn small hint-x" onClick={() => fold(i)} title={folded.has(i) ? '打開這個提示' : '關閉這個提示'}>
              {folded.has(i) ? '▸ 打開' : '✕ 關閉'}
            </button>
          </div>
          {!folded.has(i) && (
            <>
              {h.body.split('\n').map((l, j) => <p key={j}><Inline text={l} /></p>)}
              {h.code && <pre className="io hint-code">{h.code}</pre>}
            </>
          )}
        </div>
      ))}
      {shown < hints.length && (
        <button className="btn small hint-btn" onClick={() => open(shown + 1)}>
          {shown === 0 ? '💡 看提示一' : `💡 看提示${'一二三四'[shown]}`}
          <span className="muted small">　{hints[shown].title.replace(/^(提示.|ヒント \d)：/, '')}</span>
        </button>
      )}
    </div>
  )
}
