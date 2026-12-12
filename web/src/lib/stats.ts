// 統計用的計算：誰被指派了哪些題目、每格狀態、每題與每位學生的彙總
import type {
  Assignment, AssignmentRecipient, GroupMember, ProgressStatus, Question, ReviewStatus, StudentProfile, Unit,
} from './types'

export interface ProgressLite {
  student_id: string
  question_id: string
  status: ProgressStatus
  review: ReviewStatus
  teacher_comment: string | null
  completed_at: string | null
  reviewed_at: string | null
  updated_at: string
}

export interface SubStat {
  student_id: string
  question_id: string
  attempts: number
  first_passed: boolean
  ever_passed: boolean
  last_submitted: string
}

export type CellState = 'not_started' | 'in_progress' | 'completed' | 'approved' | 'needs_revision'

export const CELL_LABEL: Record<CellState, string> = {
  not_started: '未開始',
  in_progress: '進行中',
  completed: '已完成',
  approved: '老師已確認',
  needs_revision: '需修改',
}

export const isDone = (c: CellState | null) => c === 'completed' || c === 'approved'

/** 每位學生被指派的題目 → 最早截止時間 */
export function assignedMap(
  assignments: Assignment[], recipients: AssignmentRecipient[], members: GroupMember[], questions: Question[],
) {
  const map = new Map<string, Map<string, string | null>>()
  const byUnit = new Map<string, Question[]>()
  questions.forEach((q) => byUnit.set(q.unit_id, [...(byUnit.get(q.unit_id) ?? []), q]))
  for (const a of assignments) {
    const qs = a.unit_id ? byUnit.get(a.unit_id) ?? [] : questions.filter((q) => q.id === a.question_id)
    const studentIds = new Set<string>()
    recipients.filter((r) => r.assignment_id === a.id).forEach((r) => {
      if (r.student_id) studentIds.add(r.student_id)
      if (r.group_id) members.filter((m) => m.group_id === r.group_id).forEach((m) => studentIds.add(m.student_id))
    })
    for (const sid of studentIds) {
      if (!map.has(sid)) map.set(sid, new Map())
      const m = map.get(sid)!
      for (const q of qs) {
        const prev = m.get(q.id)
        if (prev === undefined) m.set(q.id, a.due_at)
        else if (a.due_at && (!prev || a.due_at < prev)) m.set(q.id, a.due_at)
      }
    }
  }
  return map
}

export function cellState(p: ProgressLite | undefined): CellState {
  if (!p) return 'not_started'
  if (p.review === 'needs_revision') return 'needs_revision'
  if (p.status === 'completed' || p.status === 'io_passed') return p.review === 'approved' ? 'approved' : 'completed'
  return p.status === 'in_progress' ? 'in_progress' : 'not_started'
}

export interface QuestionStat {
  question: Question
  unit: Unit | undefined
  assigned: number
  completed: number
  stuck: number // 有作答但還沒完成
  notStarted: number
  needsRevision: number
  avgAttempts: number | null
  firstTryRate: number | null
  completionRate: number
}

export interface StudentStat {
  student: StudentProfile
  assigned: number
  completed: number
  needsRevision: number
  attempts: number
  lastSubmitted: string | null
  completionRate: number
}

export function buildStats(opts: {
  students: StudentProfile[]
  questions: Question[]
  units: Unit[]
  assigned: Map<string, Map<string, string | null>>
  progress: ProgressLite[]
  subs: SubStat[]
}) {
  const { students, questions, units, assigned, progress, subs } = opts
  const progKey = new Map(progress.map((p) => [`${p.student_id}|${p.question_id}`, p]))
  const subKey = new Map(subs.map((s) => [`${s.student_id}|${s.question_id}`, s]))
  const cell = (sid: string, qid: string): CellState | null =>
    assigned.get(sid)?.has(qid) ? cellState(progKey.get(`${sid}|${qid}`)) : null

  // 只保留至少指派給一位學生的題目
  const qs = questions.filter((q) => students.some((s) => assigned.get(s.id)?.has(q.id)))

  const questionStats: QuestionStat[] = qs.map((q) => {
    let n = 0, done = 0, stuck = 0, needs = 0, attemptsSum = 0, attempted = 0, firstOk = 0
    for (const s of students) {
      const c = cell(s.id, q.id)
      if (c === null) continue
      n++
      const st = subKey.get(`${s.id}|${q.id}`)
      if (st) {
        attempted++
        attemptsSum += st.attempts
        if (st.first_passed) firstOk++
      }
      if (isDone(c)) done++
      else if (c !== 'not_started' || st) stuck++
      if (c === 'needs_revision') needs++
    }
    return {
      question: q,
      unit: units.find((u) => u.id === q.unit_id),
      assigned: n,
      completed: done,
      stuck,
      notStarted: n - done - stuck,
      needsRevision: needs,
      avgAttempts: attempted ? attemptsSum / attempted : null,
      firstTryRate: attempted ? firstOk / attempted : null,
      completionRate: n ? done / n : 0,
    }
  })

  const studentStats: StudentStat[] = students.map((s) => {
    let n = 0, done = 0, needs = 0, attempts = 0
    let last: string | null = null
    for (const q of qs) {
      const c = cell(s.id, q.id)
      if (c === null) continue
      n++
      if (isDone(c)) done++
      if (c === 'needs_revision') needs++
      const st = subKey.get(`${s.id}|${q.id}`)
      if (st) {
        attempts += st.attempts
        if (!last || st.last_submitted > last) last = st.last_submitted
      }
    }
    return { student: s, assigned: n, completed: done, needsRevision: needs, attempts, lastSubmitted: last, completionRate: n ? done / n : 0 }
  })

  return { questions: qs, questionStats, studentStats, cell, progKey, subKey }
}

export const pct = (x: number | null) => (x === null ? '—' : `${Math.round(x * 100)}%`)
