import { useState } from 'react'
import type { CompareMode } from '../lib/types'
import { lineDiff, visualizeWhitespace } from '../runner/compare'

export default function DiffView({
  actual,
  expected,
  mode,
}: {
  actual: string
  expected: string
  mode: CompareMode
}) {
  const [showWs, setShowWs] = useState(false)
  const rows = lineDiff(actual, expected, mode)
  const firstBad = rows.find((r) => !r.same)
  const fmt = (s: string | null) => (s === null ? '（沒有這一行）' : showWs ? visualizeWhitespace(s) : s || ' ')
  return (
    <div className="diff">
      <div className="diff-bar">
        {firstBad ? (
          <span className="bad-text">第 {firstBad.lineNo} 行開始不一致</span>
        ) : (
          <span className="muted">內容相同</span>
        )}
        <label className="ws-toggle">
          <input type="checkbox" checked={showWs} onChange={(e) => setShowWs(e.target.checked)} />
          顯示空白（· 空格、→ Tab）
        </label>
      </div>
      <table>
        <thead>
          <tr>
            <th className="ln">#</th>
            <th>預期輸出</th>
            <th>你的輸出</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.lineNo} className={r.same ? '' : 'row-bad'}>
              <td className="ln">{r.lineNo}</td>
              <td className={r.expected === null ? 'missing' : ''}>
                <pre>{fmt(r.expected)}</pre>
              </td>
              <td className={r.actual === null ? 'missing' : ''}>
                <pre>{fmt(r.actual)}</pre>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
