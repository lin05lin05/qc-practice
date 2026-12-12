export type Role = 'student' | 'teacher' | 'admin'
export type IoMode = 'separate' | 'interactive'
export type CompareMode = 'normalized' | 'strict' | 'tokens'

export interface Profile {
  id: string
  username: string
  display_name: string
  role: Role
}

export interface Unit {
  id: string
  code: string
  title: string
  description: string | null
  sort_order: number
}

export interface Question {
  id: string
  unit_id: string
  code: string
  title: string
  description_md: string
  input_spec: string | null
  output_spec: string | null
  io_mode: IoMode
  sort_order: number
  is_published: boolean
  hints?: QuestionHint[] | null
}

export interface QuestionHint {
  title: string
  body: string
  code: string | null
}

export interface TestCase {
  id: string
  question_id: string
  input: string
  expected_output: string
  is_sample: boolean
  compare: CompareMode
  files_before: Record<string, string> | null
  files_after: Record<string, string | null> | null
  sort_order: number
}

export interface Solution {
  question_id: string
  code: string
  note: string
}

// 匯入用 JSON 格式（由 bank/verify_bank.py 產生）
export interface BankFile {
  version: number
  units: { code: string; title: string; description?: string; sort_order?: number }[]
  questions: {
    code: string
    unit_code: string
    title: string
    description_md: string
    input_spec?: string
    output_spec?: string
    io_mode?: IoMode
    sort_order?: number
    solution?: { code: string; note?: string }
    test_cases?: Omit<TestCase, 'id' | 'question_id'>[]
  }[]
}

// ───────── Phase 2 ─────────
export type ProgressStatus = 'not_started' | 'in_progress' | 'io_passed' | 'completed'

export const STATUS_LABEL: Record<ProgressStatus, string> = {
  not_started: '未開始',
  in_progress: '進行中',
  io_passed: '通過測資・待確認',
  completed: '已完成',
}

export interface StudentProfile extends Profile {
  created_by: string | null
  created_at: string
}

export interface Group {
  id: string
  name: string
  teacher_id: string
  created_at: string
  account_prefix?: string | null
}

export interface GroupMember {
  group_id: string
  student_id: string
}

export interface Assignment {
  id: string
  teacher_id: string
  unit_id: string | null
  question_id: string | null
  title: string | null
  due_at: string | null
  created_at: string
}

export interface AssignmentRecipient {
  id: string
  assignment_id: string
  student_id: string | null
  group_id: string | null
}

export interface TaskRow {
  assignment_id: string
  assignment_title: string | null
  due_at: string | null
  assigned_at: string
  unit_code: string
  unit_title: string
  is_unit_assignment: boolean
  question_id: string
  question_code: string
  question_title: string
  question_sort: number
  status: ProgressStatus
  completed_at: string | null
  review?: ReviewStatus
  has_comment?: boolean
}

export interface ProgressRow {
  student_id: string
  username: string
  display_name: string
  total: number
  completed: number
  io_passed: number
  in_progress: number
  last_activity: string | null
}

export interface SubmitResult {
  submission_id: string
  passed_count: number
  total_count: number
  io_passed: boolean
  results: { test_case_id: string; is_sample: boolean; passed: boolean }[]
}

// ───────── Phase 3 ─────────
export type ReviewStatus = 'unreviewed' | 'approved' | 'needs_revision'

export interface Submission {
  id: string
  student_id: string
  question_id: string
  code: string
  results: {
    test_case_id: string
    is_sample: boolean
    passed: boolean
    actual_output: string
    stderr: string
    error_type: string | null
    time_ms: number | null
  }[]
  passed_count: number
  total_count: number
  io_passed: boolean
  hardcode_flags: string[]
  created_at: string
}

export interface QuestionProgress {
  student_id: string
  question_id: string
  status: ProgressStatus
  completed_at: string | null
  review: ReviewStatus
  teacher_comment: string | null
  reviewed_at: string | null
  updated_at: string
  hints_used?: number
}

export const HARDCODE_LABEL: Record<string, string> = {
  no_input: '沒有讀取輸入',
  contains_expected_output: '程式碼含範例輸出字串',
}
