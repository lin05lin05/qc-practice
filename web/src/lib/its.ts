// ITS 觀念選擇題：型別與共用小工具
export interface ItsSection {
  id: string
  code: string
  domain_no: number
  domain_title: string
  title: string
  sort_order: number
  is_published: boolean
}

export interface ItsQuestion {
  id: string
  section_id: string
  code: string
  qtype: 'single' | 'multi'
  stem: string
  code_snippet: string | null
  options: string[]
  sort_order: number
  is_published: boolean
}

export interface ItsAnswer {
  question_id: string
  answer: number[]
  explanation: string
}

export interface ItsAttempt {
  id: string
  student_id: string
  section_id: string | null
  mode: 'normal' | 'retry'
  question_ids: string[]
  answers: Record<string, number[]>
  correct_ids: string[]
  score: number
  total: number
  created_at: string
}

export interface ItsState {
  student_id: string
  question_id: string
  last_correct: boolean
  wrong_count: number
  correct_count: number
  updated_at: string
}

export interface ItsResult {
  question_id: string
  chosen: number[]
  answer: number[]
  correct: boolean
  explanation: string
}

export const OPTION_LETTERS = 'ABCDEFGH'

export function sameSet(a: number[], b: number[]) {
  const x = [...new Set(a)].sort()
  const y = [...new Set(b)].sort()
  return x.length === y.length && x.every((v, i) => v === y[i])
}

export const pctText = (score: number, total: number) => (total ? `${Math.round((score / total) * 100)}%` : '—')

export function scoreTone(score: number, total: number): 'great' | 'ok' | 'low' {
  const r = total ? score / total : 0
  return r >= 0.8 ? 'great' : r >= 0.6 ? 'ok' : 'low'
}

// 依小節順序排序題目
export function sortQuestions(qs: ItsQuestion[], sections: ItsSection[]) {
  const order = new Map(sections.map((s) => [s.id, s.sort_order]))
  return [...qs].sort((a, b) => (order.get(a.section_id) ?? 0) - (order.get(b.section_id) ?? 0) || a.sort_order - b.sort_order)
}

export interface ItsBankFile {
  sections: { code: string; domain_no: number; domain_title: string; title: string; sort_order?: number }[]
  questions: {
    section_code: string; code: string; qtype: 'single' | 'multi'; stem: string; code_snippet?: string | null
    options: string[]; answer: number[]; explanation?: string; sort_order?: number
  }[]
}

export function validateItsBank(d: unknown): string | null {
  const b = d as ItsBankFile
  if (!b || !Array.isArray(b.sections) || !Array.isArray(b.questions)) return '格式錯誤：需要 sections 與 questions 兩個陣列'
  const codes = new Set(b.sections.map((s) => s.code))
  for (const q of b.questions) {
    if (!q.code || !q.stem || !Array.isArray(q.options) || q.options.length < 2) return `題目 ${q.code ?? '(無代碼)'} 缺少題目或選項`
    if (!codes.has(q.section_code)) return `題目 ${q.code} 的小節 ${q.section_code} 不在檔案裡`
    if (!Array.isArray(q.answer) || !q.answer.length || q.answer.some((a) => a < 0 || a >= q.options.length)) return `題目 ${q.code} 的答案不正確`
    if (q.qtype !== 'single' && q.qtype !== 'multi') return `題目 ${q.code} 的 qtype 要是 single 或 multi`
  }
  return null
}
