import { supabase } from './supabase'

export interface TqcExam { id: string; teacher_id: string; title: string; due_at: string | null; created_at: string; total_score: number }
export interface TqcExamItem { exam_id: string; question_id: string; sort_order: number; points: number }
export interface TqcExamRecipient { id: string; exam_id: string; student_id: string | null; group_id: string | null }
export interface TqcExamResult {
  student_id: string; question_id: string; attempts: number; best_passed: number; total: number
  passed: boolean; last_at: string; last_submission_id: string; points: number; score: number
}

export async function loadExamResults(examId: string) {
  const { data, error } = await supabase.rpc('tqc_exam_results', { p_exam_id: examId })
  return { data: (data as TqcExamResult[]) ?? [], error }
}

export const examClosed = (e: { due_at: string | null }) => !!e.due_at && new Date(e.due_at) < new Date()

// 總分平均分給每一題（取到小數一位，最後一題補上差額，加總剛好等於總分）
export function splitPoints(total: number, n: number): number[] {
  if (n <= 0) return []
  const each = Math.floor((total / n) * 10) / 10
  const arr = Array(n).fill(each)
  arr[n - 1] = Math.round((total - each * (n - 1)) * 10) / 10
  return arr
}

// 分數顯示：整數就不帶小數
export const fmtScore = (x: number | null | undefined) => {
  const v = Math.round(Number(x ?? 0) * 10) / 10
  return Number.isInteger(v) ? String(v) : v.toFixed(1)
}
