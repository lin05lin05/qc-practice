// 顯示用的小工具
export function fmtDate(iso: string | null | undefined, withTime = true) {
  if (!iso) return ''
  const d = new Date(iso)
  const p = (n: number) => String(n).padStart(2, '0')
  const date = `${d.getFullYear()}/${p(d.getMonth() + 1)}/${p(d.getDate())}`
  return withTime ? `${date} ${p(d.getHours())}:${p(d.getMinutes())}` : date
}

export const isOverdue = (due: string | null) => Boolean(due && new Date(due).getTime() < Date.now())

// Supabase RPC 錯誤訊息轉成給人看的文字
export function errText(e: { message?: string } | null | undefined) {
  if (!e?.message) return '發生未知錯誤'
  return e.message.replace(/^.*?ERROR:\s*/, '')
}
