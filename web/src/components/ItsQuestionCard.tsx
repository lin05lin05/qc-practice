import type { ReactNode } from 'react'
import { OPTION_LETTERS, type ItsQuestion } from '../lib/its'
import { useAuth } from '../lib/auth'
import { useLang } from '../i18n'

// 題目文字中的 `程式碼` 顯示成行內程式碼
export function Inline({ text }: { text: string }) {
  const parts: ReactNode[] = []
  text.split(/(`[^`]+`)/g).forEach((p, i) => {
    if (p.startsWith('`') && p.endsWith('`') && p.length > 1) parts.push(<code key={i}>{p.slice(1, -1)}</code>)
    else if (p) parts.push(<span key={i}>{p}</span>)
  })
  return <>{parts}</>
}

// 選項：```...``` 代表執行結果，用等寬字顯示
function OptionText({ text }: { text: string }) {
  if (text.startsWith('```') && text.endsWith('```')) return <pre className="its-out">{text.slice(3, -3)}</pre>
  return <span className="its-opt-text"><Inline text={text} /></span>
}

interface Props {
  q: ItsQuestion
  index: number
  chosen: number[]
  onChange?: (next: number[]) => void
  // 有傳 answer 代表顯示結果模式
  answer?: number[]
  explanation?: string
  correct?: boolean
  extra?: ReactNode
}

export default function ItsQuestionCard({ q, index, chosen, onChange, answer, explanation, correct, extra }: Props) {
  const showResult = answer !== undefined
  const { profile } = useAuth()
  const { ja } = useLang()
  const jq = ja?.its[q.code] // 日文版（切換成日文時）
  const stem = jq?.stem ?? q.stem
  const options = jq?.options && jq.options.length === q.options.length ? jq.options : q.options
  const expl = (jq?.explanation ?? explanation) || ''
  const pick = (i: number) => {
    if (!onChange || showResult) return
    if (q.qtype === 'single') onChange([i])
    else onChange(chosen.includes(i) ? chosen.filter((x) => x !== i) : [...chosen, i].sort())
  }
  return (
    <section className={`card its-q ${showResult ? (correct ? 'its-right' : 'its-wrong') : ''}`} id={`q-${q.code}`}>
      <div className="its-q-head">
        <span className="its-no">{index}</span>
        <span className="muted small">{q.code} ・ {q.qtype === 'multi' ? '多選題' : '單選題'}</span>
        {showResult && <span className={`its-mark ${correct ? 'ok' : 'bad'}`}>{correct ? '✓ 答對' : '✗ 答錯'}</span>}
        {extra}
        {q.id !== 'preview' && profile?.role !== 'admin' && (
          <button type="button" className="link-btn small its-report" title="題目有問題？回報給管理員"
            onClick={() => window.dispatchEvent(new CustomEvent('open-report', { detail: { itsCode: q.code } }))}>回報這題</button>
        )}
      </div>
      <p className="its-stem" data-i18n-skip><Inline text={stem} /></p>
      {q.code_snippet && <pre className="io its-code">{q.code_snippet}</pre>}
      <div className="its-options" role={q.qtype === 'single' ? 'radiogroup' : 'group'}>
        {options.map((o, i) => {
          const isChosen = chosen.includes(i)
          const isAnswer = showResult && answer!.includes(i)
          const cls = ['its-opt', isChosen ? 'chosen' : '', isAnswer ? 'answer' : '', showResult && isChosen && !isAnswer ? 'wrong-pick' : ''].join(' ')
          return (
            <label key={i} className={cls}>
              <input
                type={q.qtype === 'single' ? 'radio' : 'checkbox'}
                name={`opt-${q.id}`}
                checked={isChosen}
                disabled={showResult || !onChange}
                onChange={() => pick(i)}
              />
              <span className="its-letter">{OPTION_LETTERS[i]}</span>
              <span data-i18n-skip><OptionText text={o} /></span>
              {isAnswer && <span className="its-tag ok">正解</span>}
              {showResult && isChosen && !isAnswer && <span className="its-tag bad">你的選擇</span>}
            </label>
          )
        })}
      </div>
      {showResult && (
        <div className="its-explain">
          <strong>💡 解析</strong>
          {!correct && <span className="muted small"> 正確答案：{answer!.map((a) => OPTION_LETTERS[a]).join('、')}{chosen.length ? `；你選了 ${chosen.map((a) => OPTION_LETTERS[a]).join('、')}` : '；沒有作答'}</span>}
          {expl ? <p data-i18n-skip><Inline text={expl} /></p> : <p>（沒有解析）</p>}
        </div>
      )}
    </section>
  )
}
