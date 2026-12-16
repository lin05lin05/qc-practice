import { translateWorkbook } from '../i18n'
// 匯出 Excel（ExcelJS 只在按下匯出時才載入，不影響平常開網頁的速度）
import type { Question, StudentProfile, Unit } from './types'
import { CELL_LABEL, type CellState, type ProgressLite, type QuestionStat, type StudentStat, type SubStat } from './stats'
import { fmtDate } from './format'

const FILL: Record<CellState, string> = {
  not_started: 'FFEEF0F3',
  in_progress: 'FFFFF3CD',
  completed: 'FFD9F2E4',
  approved: 'FFA8E0C1',
  needs_revision: 'FFFADADA',
}

export async function exportWorkbook(opts: {
  scopeLabel: string
  students: StudentProfile[]
  questions: Question[]
  units: Unit[]
  cell: (sid: string, qid: string) => CellState | null
  progKey: Map<string, ProgressLite>
  subKey: Map<string, SubStat>
  questionStats: QuestionStat[]
  studentStats: StudentStat[]
}) {
  const ExcelJS = (await import('exceljs')).default
  const wb = new ExcelJS.Workbook()
  wb.creator = '程式訓練基地'
  wb.created = new Date()
  const { students, questions, units, cell, progKey, subKey, questionStats, studentStats } = opts
  const header = (ws: import('exceljs').Worksheet) => {
    const row = ws.getRow(1)
    row.font = { bold: true }
    row.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFE8F0FD' } }
    ws.views = [{ state: 'frozen', xSplit: 0, ySplit: 1 }]
  }

  // 1. 進度總表：學生 × 題目
  const ws1 = wb.addWorksheet('進度總表')
  ws1.addRow(['帳號', '姓名', ...questions.map((q) => q.code), '已完成', '指派題數', '完成率'])
  header(ws1)
  ws1.views = [{ state: 'frozen', xSplit: 2, ySplit: 1 }]
  for (const s of students) {
    const st = studentStats.find((x) => x.student.id === s.id)!
    const row = ws1.addRow([
      s.username, s.display_name,
      ...questions.map((q) => {
        const c = cell(s.id, q.id)
        return c === null ? '' : CELL_LABEL[c]
      }),
      st.completed, st.assigned, st.assigned ? st.completionRate : null,
    ])
    questions.forEach((q, i) => {
      const c = cell(s.id, q.id)
      if (c) row.getCell(3 + i).fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: FILL[c] } }
    })
    row.getCell(questions.length + 5).numFmt = '0%'
  }
  ws1.getColumn(1).width = 12
  ws1.getColumn(2).width = 12
  questions.forEach((_, i) => (ws1.getColumn(3 + i).width = 11))
  ws1.addRow([])
  const legend = ws1.addRow(['圖例', ...(Object.keys(CELL_LABEL) as CellState[]).map((k) => CELL_LABEL[k])])
  ;(Object.keys(CELL_LABEL) as CellState[]).forEach((k, i) => {
    legend.getCell(2 + i).fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: FILL[k] } }
  })

  // 2. 批改紀錄：每位學生每題一列
  const ws2 = wb.addWorksheet('批改紀錄')
  ws2.addRow(['帳號', '姓名', '單元', '題號', '題目', '狀態', '提交次數', '第一次就通過', '完成時間', '批改時間', '老師評語'])
  header(ws2)
  for (const s of students) {
    for (const q of questions) {
      const c = cell(s.id, q.id)
      if (c === null) continue
      const p = progKey.get(`${s.id}|${q.id}`)
      const sub = subKey.get(`${s.id}|${q.id}`)
      const row = ws2.addRow([
        s.username, s.display_name, units.find((u) => u.id === q.unit_id)?.code ?? '', q.code, q.title,
        CELL_LABEL[c], sub?.attempts ?? 0, sub ? (sub.first_passed ? '是' : '否') : '',
        p?.completed_at ? fmtDate(p.completed_at) : '', p?.reviewed_at ? fmtDate(p.reviewed_at) : '', p?.teacher_comment ?? '',
      ])
      row.getCell(6).fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: FILL[c] } }
    }
  }
  ;[12, 12, 8, 8, 22, 12, 10, 12, 18, 18, 40].forEach((w, i) => (ws2.getColumn(i + 1).width = w))

  // 3. 題目統計
  const ws3 = wb.addWorksheet('題目統計')
  ws3.addRow(['單元', '題號', '題目', '指派人數', '已完成', '完成率', '卡住人數', '未開始', '需修改', '平均提交次數', '一次就通過率'])
  header(ws3)
  for (const x of questionStats) {
    const row = ws3.addRow([
      x.unit?.code ?? '', x.question.code, x.question.title, x.assigned, x.completed, x.completionRate,
      x.stuck, x.notStarted, x.needsRevision,
      x.avgAttempts === null ? null : Math.round(x.avgAttempts * 10) / 10,
      x.firstTryRate,
    ])
    row.getCell(6).numFmt = '0%'
    row.getCell(11).numFmt = '0%'
  }
  ;[8, 8, 22, 10, 8, 8, 10, 8, 8, 12, 12].forEach((w, i) => (ws3.getColumn(i + 1).width = w))

  // 4. 學生統計
  const ws4 = wb.addWorksheet('學生統計')
  ws4.addRow(['帳號', '姓名', '指派題數', '已完成', '完成率', '需修改', '總提交次數', '最後提交'])
  header(ws4)
  for (const x of studentStats) {
    const row = ws4.addRow([
      x.student.username, x.student.display_name, x.assigned, x.completed, x.assigned ? x.completionRate : null,
      x.needsRevision, x.attempts, x.lastSubmitted ? fmtDate(x.lastSubmitted) : '',
    ])
    row.getCell(5).numFmt = '0%'
  }
  ;[12, 12, 10, 8, 8, 8, 12, 18].forEach((w, i) => (ws4.getColumn(i + 1).width = w))

  translateWorkbook(wb as never)

  const buf = await wb.xlsx.writeBuffer()
  const blob = new Blob([buf], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
  const d = new Date()
  const stamp = `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = `TQC進度_${opts.scopeLabel}_${stamp}.xlsx`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}
