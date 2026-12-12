import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Group, GroupMember, Role, StudentProfile } from '../lib/types'
import { copyText, credMessage, genPassword, type Credential } from '../lib/credentials'
import CredentialsPanel from '../components/CredentialsPanel'
import ClassesSection from '../components/ClassesSection'

// 帳號與班級管理
// 管理員：老師帳號、所有學生、所有班級
// 老師：自己建立或在自己班級裡的學生、自己的班級
export default function UsersPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const [users, setUsers] = useState<StudentProfile[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  // 本次建立／重設的帳密（只存在記憶體，離開頁面就消失）
  const [creds, setCreds] = useState<Credential[]>([])
  const addCreds = (list: Credential[]) =>
    setCreds((prev) => [...prev.filter((p) => !list.some((x) => x.username === p.username)), ...list])

  const [secrets, setSecrets] = useState<Map<string, string>>(new Map())
  const load = useCallback(async () => {
    supabase.from('class_secrets').select('group_id, password').then(({ data }) =>
      setSecrets(new Map(((data as { group_id: string; password: string }[]) ?? []).map((r) => [r.group_id, r.password]))))
    const [u, g, m] = await Promise.all([
      supabase.from('profiles').select('id, username, display_name, role, created_by, created_at').order('username'),
      supabase.from('groups').select('*').order('created_at'),
      supabase.from('group_members').select('group_id, student_id'),
    ])
    setUsers((u.data as StudentProfile[]) ?? [])
    setGroups((g.data as Group[]) ?? [])
    setMembers((m.data as GroupMember[]) ?? [])
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const myGroups = useMemo(
    () => (isAdmin ? groups : groups.filter((g) => g.teacher_id === profile?.id)),
    [groups, isAdmin, profile],
  )
  const myGroupIds = useMemo(() => new Set(myGroups.map((g) => g.id)), [myGroups])
  const students = useMemo(
    () =>
      users.filter(
        (u) =>
          u.role === 'student' &&
          (isAdmin ||
            u.created_by === profile?.id ||
            members.some((m) => m.student_id === u.id && myGroupIds.has(m.group_id))),
      ),
    [users, members, myGroupIds, isAdmin, profile],
  )
  const teachers = users.filter((u) => u.role === 'teacher')
  const groupsOf = (sid: string) =>
    members.filter((m) => m.student_id === sid).map((m) => groups.find((g) => g.id === m.group_id)?.name).filter(Boolean)

  const flash = (ok: boolean, text: string) => setMsg({ ok, text })

  // 重設密碼：自動產生新密碼，結果放進「本次產生的帳號密碼」可匯出
  // 學生所在班級的統一密碼（沒有就回傳 null）
  const passwordOf = (u: StudentProfile) => {
    const gid = members.find((m) => m.student_id === u.id && secrets.has(m.group_id))?.group_id
    return gid ? secrets.get(gid) ?? null : null
  }

  const resetMany = async (list: StudentProfile[]) => {
    const done: Credential[] = []
    let failed = ''
    // 在班級裡的學生：重設成班級統一密碼；其他：產生新密碼
    const { data: sec } = await supabase.from('class_secrets').select('group_id, password')
    const secret = new Map(((sec as { group_id: string; password: string }[]) ?? []).map((r) => [r.group_id, r.password]))
    for (const u of list) {
      const gid = members.find((m) => m.student_id === u.id && secret.has(m.group_id))?.group_id
      const pw = (gid && secret.get(gid)) || genPassword()
      const { error } = await supabase.rpc('admin_reset_password', { p_user_id: u.id, p_password: pw })
      if (error) failed = errText(error)
      else done.push({ username: u.username, name: u.display_name, password: pw, role: u.role === 'teacher' ? 'teacher' : 'student', group: groupsOf(u.id).join('、') || undefined })
    }
    addCreds(done)
    flash(!failed, failed || (list.length === 1 ? `已重設 ${list[0].username} 的密碼，新密碼在下方清單` : `已重設 ${done.length} 位的密碼，新密碼在下方清單`))
  }
  const resetPassword = (u: StudentProfile) => {
    if (confirm(`要重設 ${u.display_name}（${u.username}）的密碼嗎？在班級裡的學生會改回班級統一密碼。`)) resetMany([u])
  }

  const deleteUser = async (u: StudentProfile) => {
    if (!confirm(`確定要刪除 ${u.display_name}（${u.username}）？\n他的提交紀錄與進度會一起刪除，無法復原。`)) return
    const { error } = await supabase.rpc('admin_delete_user', { p_user_id: u.id })
    await load()
    flash(!error, error ? errText(error) : `已刪除 ${u.username}`)
  }

  const renameUser = async (u: StudentProfile) => {
    const name = prompt('新的姓名', u.display_name)
    if (!name || name === u.display_name) return
    const { error } = await supabase.rpc('admin_update_name', { p_user_id: u.id, p_display_name: name })
    flash(!error, error ? errText(error) : '已更新姓名')
    load()
  }

  return (
    <div className="page">
      <h2>👥 {isAdmin ? '帳號管理' : '班級與學生帳號'}</h2>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}
      <CredentialsPanel creds={creds} onClear={() => setCreds([])} />

      {isAdmin && (
        <section className="card">
          <h3>老師帳號（{teachers.length}）</h3>
          <CreateUserForm role="teacher" groups={[]} onCreated={addCreds} onDone={(t) => { flash(true, t); load() }} onError={(t) => flash(false, t)} />
          <UserTable
            users={teachers}
            groupsOf={(tid) => {
              const gs = groups.filter((g) => g.teacher_id === tid)
              const gids = new Set(gs.map((g) => g.id))
              const n = students.filter((s) => s.created_by === tid || members.some((m) => m.student_id === s.id && gids.has(m.group_id))).length
              return [`${gs.length} 個班級、${n} 位學生`]
            }}
            groupHeader="班級"
            onReset={resetPassword}
            onResetMany={resetMany}
            onDelete={deleteUser}
            onRename={renameUser}
          />
        </section>
      )}

      {isAdmin ? (
        <>
        <details className="card history">
          <summary><strong>學生帳號（{students.length}）</strong> <span className="muted small">平常由老師管理；需要時可在這裡重設密碼或刪除</span></summary>
          <UserTable users={students} groupsOf={groupsOf} onReset={resetPassword} onResetMany={resetMany} onDelete={deleteUser} onRename={renameUser} passwordOf={passwordOf} />
        </details>
        <DangerZone onDone={(t) => { flash(true, t); setCreds([]); load() }} onError={(t) => flash(false, t)} />
        </>
      ) : (
      <>
      <ClassesSection
        classes={myGroups}
        members={members}
        students={students}
        teacherId={profile!.id}
        onChanged={load}
        onMessage={flash}
        onExport={(c) => setCreds(c)}
      />

      <section className="card">
        <h3>學生帳號（{students.length}）</h3>
        <details className="extra-create">
          <summary className="muted">個別新增一位學生</summary>
          <CreateUserForm role="student" groups={myGroups} onCreated={addCreds} onDone={(t) => { flash(true, t); load() }} onError={(t) => flash(false, t)} />
        </details>
        <UserTable groupHeader="班級" users={students} groupsOf={groupsOf} onReset={resetPassword} onResetMany={resetMany} onDelete={deleteUser} onRename={renameUser} passwordOf={passwordOf} />
      </section>
      </>
      )}
    </div>
  )
}

function CreateUserForm({
  role, groups, onDone, onError, onCreated,
}: {
  role: Role
  groups: Group[]
  onDone: (msg: string) => void
  onError: (msg: string) => void
  onCreated: (c: Credential[]) => void
}) {
  const [open, setOpen] = useState(false)
  const [username, setUsername] = useState('')
  const [name, setName] = useState('')
  const [password, setPassword] = useState(genPassword())
  const [groupId, setGroupId] = useState('')
  const [busy, setBusy] = useState(false)
  const label = role === 'teacher' ? '老師' : '學生'

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    const { error } = await supabase.rpc('admin_create_user', {
      p_username: username, p_password: password, p_display_name: name, p_role: role,
      p_group_id: groupId || null,
    })
    setBusy(false)
    if (error) return onError(errText(error))
    onCreated([{ username: username.trim().toLowerCase(), name: name.trim(), password, role: role === 'teacher' ? 'teacher' : 'student', group: groups.find((g) => g.id === groupId)?.name }])
    onDone(`已建立${label}帳號 ${username.toLowerCase()}，帳密已加到下方清單`)
    setUsername('')
    setName('')
    setPassword(genPassword())
  }

  if (!open) return <button className="btn" onClick={() => setOpen(true)}>＋ 新增{label}</button>
  return (
    <form className="inline-form" onSubmit={submit}>
      <input placeholder="帳號（英數，例 s001）" value={username} onChange={(e) => setUsername(e.target.value)} required />
      <input placeholder="姓名" value={name} onChange={(e) => setName(e.target.value)} required />
      <span className="pw-field">
        <input placeholder="密碼（至少 6 字）" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} />
        <button type="button" className="btn small" onClick={() => setPassword(genPassword())} title="重新產生密碼">🎲</button>
      </span>
      {role === 'student' && groups.length > 0 && (
        <select value={groupId} onChange={(e) => setGroupId(e.target.value)}>
          <option value="">不加入班級</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      )}
      <button className="btn primary" disabled={busy}>{busy ? '建立中…' : '建立'}</button>
      <button type="button" className="btn" onClick={() => setOpen(false)}>取消</button>
    </form>
  )
}

function UserTable({
  users, groupsOf, onReset, onResetMany, onDelete, onRename, groupHeader = '班級', passwordOf,
}: {
  passwordOf?: (u: StudentProfile) => string | null
  users: StudentProfile[]
  groupsOf: (id: string) => (string | undefined)[]
  groupHeader?: string
  onReset: (u: StudentProfile) => void
  onResetMany?: (list: StudentProfile[]) => Promise<void>
  onDelete: (u: StudentProfile) => void
  onRename: (u: StudentProfile) => void
}) {
  const [filter, setFilter] = useState('')
  const [sel, setSel] = useState<Set<string>>(new Set())
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState<string | null>(null)
  const shown = users.filter((u) => !filter || u.username.includes(filter.toLowerCase()) || u.display_name.includes(filter))
  if (!users.length) return <p className="muted">目前沒有帳號。</p>
  const toggle = (id: string) => {
    const n = new Set(sel)
    if (n.has(id)) n.delete(id)
    else n.add(id)
    setSel(n)
  }
  const allOn = shown.length > 0 && shown.every((u) => sel.has(u.id))
  const doMany = async () => {
    const list = users.filter((u) => sel.has(u.id))
    if (!confirm(`要幫這 ${list.length} 位產生新密碼嗎？舊密碼會失效，新密碼會出現在上方清單，可下載或列印帳號卡。`)) return
    setBusy(true)
    await onResetMany!(list)
    setBusy(false)
    setSel(new Set())
  }
  // 已建立的學生：用班級統一密碼組成訊息
  const msgOf = (u: StudentProfile) => {
    const pw = passwordOf?.(u)
    return pw ? credMessage({ username: u.username, name: u.display_name, password: pw, role: 'student' }) : null
  }
  const copy = async (key: string, list: StudentProfile[]) => {
    const ok = list.map(msgOf).filter((x): x is string => !!x)
    const miss = list.length - ok.length
    if (!ok.length) return alert('這些帳號不在有統一密碼的班級裡，請先「重設密碼」產生新密碼後再複製。')
    if (await copyText(ok.join('\n\n────────\n\n'))) {
      setCopied(key)
      setTimeout(() => setCopied(null), 2000)
      if (miss) alert(`已複製 ${ok.length} 位；另外 ${miss} 位不在有統一密碼的班級裡，請先重設密碼。`)
    }
  }
  return (
    <>
      <div className="inline-form">
        {users.length > 8 && <input className="filter" placeholder="搜尋帳號或姓名" value={filter} onChange={(e) => setFilter(e.target.value)} />}
        {onResetMany && (
          <button className="btn small" onClick={() => setSel(allOn ? new Set() : new Set(shown.map((u) => u.id)))}>{allOn ? '取消全選' : '☑ 全選'}</button>
        )}
        {passwordOf && sel.size > 0 && (
          <button className="btn small primary" onClick={() => copy('sel', users.filter((u) => sel.has(u.id)))}>{copied === 'sel' ? '✓ 已複製，可直接貼上傳送' : `📋 複製已選 ${sel.size} 位的帳密訊息`}</button>
        )}
        {onResetMany && sel.size > 0 && (
          <button className="btn small primary" onClick={doMany} disabled={busy}>{busy ? '處理中…' : `🔑 幫已選的 ${sel.size} 位重設密碼並匯出帳號卡`}</button>
        )}
      </div>
      <table className="data-table">
        <thead>
          <tr>
            {onResetMany && <th className="w-check"><input type="checkbox" checked={allOn} onChange={() => setSel(allOn ? new Set() : new Set(shown.map((u) => u.id)))} title="全選" /></th>}
            <th>帳號</th><th>姓名</th><th>{groupHeader}</th><th>建立時間</th><th></th>
          </tr>
        </thead>
        <tbody>
          {shown.map((u) => (
            <tr key={u.id}>
              {onResetMany && <td className="w-check"><input type="checkbox" checked={sel.has(u.id)} onChange={() => toggle(u.id)} /></td>}
              <td><code>{u.username}</code></td>
              <td>{u.display_name}</td>
              <td className="muted">{groupsOf(u.id).join('、')}</td>
              <td className="muted">{fmtDate(u.created_at, false)}</td>
              <td className="row-actions">
                {passwordOf && <button className="link-btn" onClick={() => copy(u.id, [u])} title={passwordOf(u) ? '複製網址＋帳號＋密碼' : '不在有統一密碼的班級，請先重設密碼'}>{copied === u.id ? '✓ 已複製' : '複製訊息'}</button>}
                <button className="link-btn" onClick={() => onRename(u)}>改名</button>
                <button className="link-btn" onClick={() => onReset(u)}>重設密碼</button>
                <button className="link-btn danger" onClick={() => onDelete(u)}>刪除</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}


// 管理員：一鍵清除帳號（作答、提交、進度、ITS 紀錄、回報、班級、指派全部一起刪除）
function DangerZone({ onDone, onError }: { onDone: (t: string) => void; onError: (t: string) => void }) {
  const [busy, setBusy] = useState(false)
  const run = async (scope: 'students' | 'all') => {
    const what = scope === 'students' ? '所有學生帳號' : '所有老師與學生帳號'
    const ans = prompt(`⚠ 這會刪除${what}，以及他們全部的作答、提交、進度、ITS 紀錄、問題回報${scope === 'all' ? '、班級與指派' : ''}，而且無法復原。\n管理員帳號與題庫不會被刪除。\n\n確定要執行，請輸入「確認清除」：`)
    if (ans === null) return
    if (ans.trim() !== '確認清除') return onError('沒有輸入「確認清除」，已取消')
    setBusy(true)
    const { data, error } = await supabase.rpc('admin_delete_all_accounts', { p_scope: scope, p_confirm: '確認清除' })
    setBusy(false)
    if (error) return onError(errText(error))
    const r = data as { students: number; teachers: number }
    onDone(`已清除 ${r.students} 位學生${scope === 'all' ? `、${r.teachers} 位老師` : ''}與相關紀錄`)
  }
  return (
    <section className="card danger-zone">
      <h3>⚠ 一鍵清除帳號</h3>
      <p className="muted small">例如學期結束要重新開始時使用。帳號刪除後，該帳號的所有紀錄都會一起刪除，無法復原；題庫與管理員帳號會保留。</p>
      <div className="inline-form">
        <button className="btn danger-btn" onClick={() => run('students')} disabled={busy}>{busy ? '清除中…' : '清除所有學生帳號'}</button>
        <button className="btn danger-btn" onClick={() => run('all')} disabled={busy}>{busy ? '清除中…' : '清除所有老師與學生帳號'}</button>
      </div>
    </section>
  )
}
