import { createClient } from '@supabase/supabase-js'

const url = import.meta.env.VITE_SUPABASE_URL as string | undefined
const anonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined

export const supabaseConfigured = Boolean(url && anonKey)

export const supabase = createClient(url ?? 'http://localhost', anonKey ?? 'missing-key')

// 用帳號登入：在背後轉成一個不會真的寄信的 email
export const LOGIN_EMAIL_DOMAIN = 'tqc.local'
export const usernameToEmail = (username: string) =>
  `${username.trim().toLowerCase()}@${LOGIN_EMAIL_DOMAIN}`
