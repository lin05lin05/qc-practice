import { useState } from 'react'
import { supabase } from '../lib/supabase'
import type { QuestionHint } from '../lib/types'
import { Inline } from './ItsQuestionCard'

// 解題提示：一次打開一個（提示一 → 提示二），學生打開時會記錄
export default function HintPanel({ questionId, hints, initial = 0, record }: {
  questionId: string; hints: QuestionHint[]; initial?: number; record: boolean
}) {
  const [shown, setShown] = useState(initial)
  const [closed, setClosed] = useState(false) // 打開過的提示可以收起來，想看再展開
  if (!hints?.length) return null
  const open = (n: number) => {
    setShown(n)
    setClosed(false)
    if (record) supabase.rpc('use_hint', { p_question_id: questionId, p_level: n }).then(() => {})
  }
  return (
    <div className="hint-panel">
      <div className="hint-head">
        <strong>💡 卡住了嗎？</strong>
        <span className="muted small">先自己想一想，真的卡住再一步一步打開提示。</span>
        {shown > 0 && (
          <button className="link-btn small hint-toggle" onClick={() => setClosed(!closed)}>
            {closed ? '▸ 展開提示' : '▾ 收起提示'}
          </button>
        )}
      </div>
      {!closed && hints.slice(0, shown).map((h, i) => (
        <div key={i} className="hint-card">
          <div className="hint-title">{h.title}</div>
          {h.body.split('\n').map((l, j) => <p key={j}><Inline text={l} /></p>)}
          {h.code && <pre className="io hint-code">{h.code}</pre>}
        </div>
      ))}
      {!closed && shown < hints.length && (
        <button className="btn small hint-btn" onClick={() => open(shown + 1)}>
          {shown === 0 ? '💡 看提示一' : `💡 看提示${'一二三四'[shown]}`}
          <span className="muted small">　{hints[shown].title.replace(/^(提示.|ヒント \d)：/, '')}</span>
        </button>
      )}
    </div>
  )
}
