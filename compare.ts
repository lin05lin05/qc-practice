import type { CompareMode } from '../lib/types'

// 與 runner.py 的 normalize() 規則一致
export function normalize(text: string, mode: CompareMode = 'normalized'): string {
  const t = text.replace(/\r\n?/g, '\n')
  if (mode === 'strict') return t
  if (mode === 'tokens') return t.split(/\s+/).filter(Boolean).join(' ')
  const lines = t.split('\n').map((l) => l.replace(/\s+$/, ''))
  while (lines.length && lines[lines.length - 1] === '') lines.pop()
  return lines.join('\n')
}

export function outputsMatch(actual: string, expected: string, mode: CompareMode = 'normalized') {
  return normalize(actual, mode) === normalize(expected, mode)
}

export interface DiffLine {
  lineNo: number
  expected: string | null
  actual: string | null
  same: boolean
}

// 逐行比對（以正規化後的文字為準），用來標出第幾行不一致
export function lineDiff(actual: string, expected: string, mode: CompareMode = 'normalized'): DiffLine[] {
  const a = mode === 'tokens' ? actual.replace(/\r\n?/g, '\n').split('\n') : normalize(actual, mode).split('\n')
  const e = mode === 'tokens' ? expected.replace(/\r\n?/g, '\n').split('\n') : normalize(expected, mode).split('\n')
  const n = Math.max(a.length, e.length)
  const rows: DiffLine[] = []
  for (let i = 0; i < n; i++) {
    const ai = i < a.length ? a[i] : null
    const ei = i < e.length ? e[i] : null
    const same =
      ai !== null && ei !== null &&
      (mode === 'tokens' ? normalize(ai, 'tokens') === normalize(ei, 'tokens') : ai === ei)
    rows.push({ lineNo: i + 1, expected: ei, actual: ai, same })
  }
  return rows
}

// 讓空白、Tab 看得見（diff 用）
export const visualizeWhitespace = (s: string) => s.replace(/\t/g, '→   ').replace(/ /g, '·')
