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
