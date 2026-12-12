import { createClient } from '@supabase/supabase-js'

// 容錯：去掉前後空白、結尾斜線，以及誤貼的 /rest/v1 等路徑，只保留 https://xxxx.supabase.co
const rawUrl = (import.meta.env.VITE_SUPABASE_URL as string | undefined)?.trim()
const url = rawUrl ? rawUrl.replace(/\/(rest|auth)\/v1.*$/, '').replace(/\/+$/, '') : undefined
const anonKey = (import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined)?.trim()

export const supabaseConfigured = Boolean(url && anonKey)

export const supabase = createClient(url ?? 'http://localhost', anonKey ?? 'missing-key')

// 用帳號登入：在背後轉成一個不會真的寄信的 email
export const LOGIN_EMAIL_DOMAIN = 'tqc.local'
// 容錯：如果使用者直接輸入完整 email（例如 admin@tqc.local），就照原樣使用
export const usernameToEmail = (username: string) => {
  const u = username.trim().toLowerCase()
  return u.includes('@') ? u : `${u}@${LOGIN_EMAIL_DOMAIN}`
}
