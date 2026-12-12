import { useEffect, useState, type FormEvent } from 'react'
import { supabase } from '../lib/supabase'
import { errText } from '../lib/format'
import type { Group, GroupMember, StudentProfile } from '../lib/types'
import { classMessage, copyText, genPassword, type Credential } from '../lib/credentials'

interface Props {
  classes: Group[]
  members: GroupMember[]
  students: StudentProfile[]
  teacherId: string
  onChanged: () => void
  onMessage: (ok: boolean, text: string) => void
  onShowClass: (groupId: string) => void
}

const PREFIX_RE = /^[a-z][a-z0-9_]{1,19}$/
const pad = (n: number, w: number) => String(n).padStart(w, '0')

// 班級：一次建立整班帳號（帳號 = 班級代號 + 座號，密碼全班統一），一鍵輸出網址與帳密
export default function ClassesSection({ classes, members, students, teacherId, onChanged, onMessage, onShowClass }: Props) {
  const [secrets, setSecrets] = useState<Map<string, string>>(new Map())
  const [showPw, setShowPw] = useState<Set<string>>(new Set())
  const [busy, setBusy] = useState<string | null>(null)
  const [copied, setCopied] = useState<string | null>(null)

  // 建立班級表單
  const [name, setName] = useState('')
  const [prefix, setPrefix] = useState('')
  const [count, setCount] = useState(30)
  const [names, setNames] = useState('')
  const [password, setPassword] = useState(genPassword())
  const [mode, setMode] = useState<'class' | 'one'>('class')

  const loadSecrets = async () => {
    const { data } = await supabase.from('class_secrets').select('group_id, password')
    setSecrets(new Map(((data as { group_id: string; password: string }[]) ?? []).map((r) => [r.group_id, r.password])))
  }
  useEffect(() => { loadSecrets() }, [classes.length])

  const studentsOf = (gid: string) =>
    students.filter((s) => members.some((m) => m.group_id === gid && m.student_id === s.id)).sort((a, b) => a.username.localeCompare(b.username))

  // 建立 n 個帳號：從 start 號開始
  const createAccounts = async (g: { id: string; name: string; account_prefix: string }, pw: string, start: number, list: string[]) => {
    const width = Math.max(2, String(start + list.length - 1).length)
    const made: Credential[] = []
    const errors: string[] = []
    for (let i = 0; i < list.length; i++) {
      const no = start + i
      const username = `${g.account_prefix}${pad(no, width)}`
      const display = list[i] || `${g.name} ${pad(no, 2)}號`
      setBusy(`建立帳號中… ${i + 1} / ${list.length}`)
      const { data: sid, error } = await supabase.rpc('admin_create_user', {
        p_username: username, p_password: pw, p_display_name: display, p_role: 'student', p_group_id: g.id,
      })
      if (error) errors.push(`${username}：${errText(error)}`)
      else {
        await supabase.from('student_secrets').upsert({ student_id: sid as string, password: pw })
        made.push({ username, name: display, password: pw, role: 'student', group: g.name })
      }
    }
    return { made, errors }
  }

  const create = async (e: FormEvent) => {
    e.preventDefault()
    const p = prefix.trim().toLowerCase()
    if (!name.trim()) return onMessage(false, '請輸入班級名稱')
    if (!PREFIX_RE.test(p)) return onMessage(false, '帳號開頭要用英文字母開頭，只能有小寫英文、數字或 _（2～20 字），例如 c701')
    if (password.length < 6) return onMessage(false, '密碼至少 6 個字元')
    const nameList = names.split('\n').map((x) => x.trim()).filter(Boolean)
    const n = nameList.length || count
    if (n < 1 || n > 100) return onMessage(false, '人數請介於 1～100')
    setBusy('建立班級中…')
    const { data: g, error } = await supabase.from('groups').insert({ name: name.trim(), teacher_id: teacherId, account_prefix: p }).select('*').single()
    if (error || !g) {
      setBusy(null)
      return onMessage(false, errText(error!))
    }
    const e2 = (await supabase.from('class_secrets').insert({ group_id: (g as Group).id, password })).error
    if (e2) {
      setBusy(null)
      return onMessage(false, errText(e2))
    }
    const list = nameList.length ? nameList : Array.from({ length: n }, () => '')
    const { made, errors } = await createAccounts({ id: (g as Group).id, name: name.trim(), account_prefix: p }, password, 1, list)
    setBusy(null)
    onShowClass((g as Group).id)
    onMessage(!errors.length, errors.length ? `建立了 ${made.length} 個帳號，${errors.length} 個失敗：${errors.slice(0, 3).join('；')}` : `已建立班級「${name.trim()}」與 ${made.length} 個帳號（${made[0]?.username}～${made[made.length - 1]?.username}）`)
    setName('')
    setPrefix('')
    setNames('')
    setPassword(genPassword())
    onChanged()
  }

  const addStudents = async (g: Group) => {
    const pw = secrets.get(g.id)
    if (!g.account_prefix || !pw) return onMessage(false, '這個班級還沒設定帳號開頭或統一密碼')
    const ans = prompt(`要在「${g.name}」再加幾位學生？（也可以貼上姓名，用逗號分隔）`, '1')
    if (!ans) return
    const nameList = ans.split(/[,，、\n]/).map((x) => x.trim()).filter(Boolean)
    const asNum = nameList.length === 1 && /^\d+$/.test(nameList[0]) ? Number(nameList[0]) : null
    const list = asNum ? Array.from({ length: Math.min(asNum, 100) }, () => '') : nameList
    const nums = studentsOf(g.id).map((s) => Number(s.username.slice(g.account_prefix!.length))).filter((x) => !isNaN(x))
    const start = (nums.length ? Math.max(...nums) : 0) + 1
    const { made, errors } = await createAccounts({ id: g.id, name: g.name, account_prefix: g.account_prefix }, pw, start, list)
    setBusy(null)
    onShowClass(g.id)
    onMessage(!errors.length, errors.length ? errors.slice(0, 3).join('；') : `已新增 ${made.length} 位學生`)
    onChanged()
  }

  const exportClass = async (g: Group) => {
    const pw = secrets.get(g.id)
    const list = studentsOf(g.id)
    if (!list.length) return onMessage(false, '這個班級還沒有學生')
    if (!pw) return onMessage(false, '這個班級還沒有設定統一密碼，請先按「設定統一密碼」')
    onShowClass(g.id)
    if (await copyText(classMessage(g.name, pw, list.map((s) => ({ username: s.username, name: s.display_name }))))) {
      setCopied(g.id)
      setTimeout(() => setCopied(null), 2500)
    }
  }

  // 設定／更改統一密碼：全班學生的密碼一起改成新的
  const setClassPassword = async (g: Group) => {
    const pw = prompt(`設定「${g.name}」的統一密碼（至少 6 個字元）。\n全班 ${studentsOf(g.id).length} 位學生的密碼都會改成這個。`, secrets.get(g.id) ?? genPassword())
    if (!pw) return
    if (pw.length < 6) return onMessage(false, '密碼至少 6 個字元')
    setBusy('更新密碼中…')
    const { error } = await supabase.from('class_secrets').upsert({ group_id: g.id, password: pw })
    if (error) {
      setBusy(null)
      return onMessage(false, errText(error))
    }
    let fail = 0
    for (const s of studentsOf(g.id)) {
      const r = await supabase.rpc('admin_reset_password', { p_user_id: s.id, p_password: pw })
      if (r.error) fail++
      else await supabase.from('student_secrets').upsert({ student_id: s.id, password: pw, updated_at: new Date().toISOString() })
    }
    setBusy(null)
    await loadSecrets()
    onChanged()
    onMessage(!fail, fail ? `${fail} 位學生的密碼更新失敗` : `「${g.name}」全班密碼已改成新的統一密碼`)
  }

  const removeClass = async (g: Group) => {
    const list = studentsOf(g.id)
    if (!confirm(`確定刪除班級「${g.name}」？`)) return
    const alsoAccounts = list.length > 0 && confirm(`要一起刪除班上 ${list.length} 個學生帳號嗎？\n按「確定」會連同作答紀錄一起刪除；按「取消」只刪除班級、保留帳號。`)
    setBusy('刪除中…')
    if (alsoAccounts) for (const s of list) await supabase.rpc('admin_delete_user', { p_user_id: s.id })
    const { error } = await supabase.from('groups').delete().eq('id', g.id)
    setBusy(null)
    if (error) return onMessage(false, errText(error))
    onMessage(true, `已刪除班級「${g.name}」${alsoAccounts ? `與 ${list.length} 個帳號` : ''}`)
    onChanged()
  }

  const previewUser = PREFIX_RE.test(prefix.trim().toLowerCase()) ? `${prefix.trim().toLowerCase()}01` : 'c70101'
  const nCount = names.split('\n').filter((x) => x.trim()).length || count

  return (
    <>
      <section className="card">
        <div className="tasks-head">
          <h3 style={{ margin: 0 }}>🏫 建立班級／學生帳號</h3>
          <div className="seg">
            <button type="button" className={mode === 'class' ? 'on' : ''} onClick={() => setMode('class')}>建立整班</button>
            <button type="button" className={mode === 'one' ? 'on' : ''} onClick={() => setMode('one')}>新增一位學生</button>
          </div>
        </div>
        {mode === 'one' ? <OneStudent classes={classes} secrets={secrets} onDone={(gid, t) => { onMessage(true, t); if (gid) onShowClass(gid); onChanged() }} onError={(t) => onMessage(false, t)} /> : (
        <form className="class-form" onSubmit={create}>
          <label className="field">班級名稱<input value={name} onChange={(e) => setName(e.target.value)} placeholder="例：七年一班" /></label>
          <label className="field">帳號開頭（英文＋數字）<input value={prefix} onChange={(e) => setPrefix(e.target.value)} placeholder="例：c701" /></label>
          <label className="field">人數<input type="number" min={1} max={100} value={count} onChange={(e) => setCount(Number(e.target.value) || 1)} disabled={!!names.trim()} /></label>
          <label className="field">統一密碼
            <span className="pw-field"><input value={password} onChange={(e) => setPassword(e.target.value)} />
              <button type="button" className="btn small" onClick={() => setPassword(genPassword())} title="重新產生">🎲</button></span>
          </label>
          <label className="field wide">學生姓名（選填，一行一位；不填就用「班級 + 座號」當名字）
            <textarea rows={3} value={names} onChange={(e) => setNames(e.target.value)} placeholder={'（例如）\n陳小明\n林小華'} />
          </label>
          <p className="muted small wide">會建立 <b>{nCount}</b> 個帳號：<code>{previewUser}</code>、<code>{previewUser.replace(/01$/, '02')}</code>…，密碼都是 <code>{password}</code>。</p>
          <button className="btn primary" disabled={!!busy}>{busy ?? '建立班級與帳號'}</button>
        </form>
        )}
      </section>

      <section className="card">
        <h3>我的班級（{classes.length}）</h3>
        {busy && <p className="warn-text">{busy}</p>}
        {!classes.length && <p className="muted">還沒有班級，先在上面建立一個吧！</p>}
        <div className="class-list">
          {classes.map((g) => {
            const list = studentsOf(g.id)
            const pw = secrets.get(g.id)
            return (
              <div key={g.id} className="class-card">
                <div className="class-main">
                  <b className="class-name">{g.name}</b>
                  <span className="muted small">{list.length} 位學生{g.account_prefix ? ` ・ 帳號 ${list[0]?.username ?? g.account_prefix + '01'}～${list[list.length - 1]?.username ?? ''}` : ''}</span>
                  <span className="small">密碼：{pw ? <><code className="pw">{showPw.has(g.id) ? pw : '••••••'}</code>
                    <button className="link-btn small" onClick={() => { const n = new Set(showPw); if (n.has(g.id)) n.delete(g.id); else n.add(g.id); setShowPw(n) }}>{showPw.has(g.id) ? '隱藏' : '顯示'}</button></> : <span className="muted">未設定</span>}</span>
                </div>
                <div className="class-actions">
                  <button className="btn small primary" onClick={() => exportClass(g)} disabled={!!busy}>{copied === g.id ? '✓ 已複製，可直接貼上傳送' : '📤 一鍵輸出帳密'}</button>
                  {g.account_prefix && pw && <button className="btn small" onClick={() => addStudents(g)} disabled={!!busy}>＋ 加學生</button>}
                  <button className="btn small" onClick={() => setClassPassword(g)} disabled={!!busy}>{pw ? '改統一密碼' : '設定統一密碼'}</button>
                  <button className="link-btn danger small" onClick={() => removeClass(g)} disabled={!!busy}>刪除班級</button>
                </div>
              </div>
            )
          })}
        </div>
      </section>
    </>
  )
}

// 新增一位學生：可放進班級（預設用班級統一密碼），也可以不放班級
function OneStudent({ classes, secrets, onDone, onError }: {
  classes: Group[]; secrets: Map<string, string>; onDone: (gid: string | null, t: string) => void; onError: (t: string) => void
}) {
  const [username, setUsername] = useState('')
  const [name, setName] = useState('')
  const [groupId, setGroupId] = useState(classes[0]?.id ?? '')
  const [password, setPassword] = useState(secrets.get(classes[0]?.id ?? '') ?? genPassword())
  const [busy, setBusy] = useState(false)
  const pickClass = (gid: string) => {
    setGroupId(gid)
    if (secrets.get(gid)) setPassword(secrets.get(gid)!)
  }
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    const { data: sid, error } = await supabase.rpc('admin_create_user', {
      p_username: username, p_password: password, p_display_name: name, p_role: 'student', p_group_id: groupId || null,
    })
    if (!error) await supabase.from('student_secrets').upsert({ student_id: sid as string, password })
    setBusy(false)
    if (error) return onError(errText(error))
    onDone(groupId || null, `已新增學生 ${username.trim().toLowerCase()}`)
    setUsername('')
    setName('')
  }
  return (
    <form className="class-form" onSubmit={submit}>
      <label className="field">帳號<input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="例：c70131" required /></label>
      <label className="field">姓名<input value={name} onChange={(e) => setName(e.target.value)} placeholder="例：王小明" required /></label>
      <label className="field">班級
        <select value={groupId} onChange={(e) => pickClass(e.target.value)}>
          <option value="">不放進班級</option>
          {classes.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      </label>
      <label className="field">密碼
        <span className="pw-field"><input value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} />
          <button type="button" className="btn small" onClick={() => setPassword(genPassword())} title="重新產生">🎲</button></span>
      </label>
      <button className="btn primary" disabled={busy}>{busy ? '建立中…' : '新增學生'}</button>
    </form>
  )
}
