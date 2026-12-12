import type { ReactNode } from 'react'
import Mascot from './Mascot'

const WORDS = {
  great: ['太厲害了！', '觀念超清楚，糰糰幫你拍拍手～'],
  ok: ['不錯喔！', '再把錯的題目看一次解析就更穩了。'],
  low: ['沒關係，慢慢來', '先看解析，再用「錯題再考」複習一次吧！'],
}

export default function ItsResultBanner({ score, total, tone, children, title }: {
  score: number; total: number; tone: 'great' | 'ok' | 'low'; children?: ReactNode; title?: string
}) {
  const [head, sub] = WORDS[tone]
  return (
    <div className={`card its-banner tone-${tone}`}>
      <Mascot size={96} mood={tone === 'low' ? 'think' : 'happy'} className={tone === 'great' ? 'bounce' : ''} />
      <div className="its-banner-main">
        <div className="its-score"><b>{score}</b> / {total}<span className="muted small">　答對 {total ? Math.round((score / total) * 100) : 0}%</span></div>
        <div className="its-banner-text"><strong>{title ?? head}</strong> <span className="muted">{title ? '' : sub}</span></div>
        {children}
      </div>
    </div>
  )
}
