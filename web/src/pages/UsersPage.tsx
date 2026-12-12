import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText, fmtDate } from '../lib/format'
import type { Group, GroupMember, Role, StudentProfile } from '../lib/types'

// 帳號與群組管理
// 管理員：老師帳號、所有學生、所有群組
// 老師：自己建立或在自己群組裡的學生、自己的群組
export default function UsersPage() {
  const { profile } = useAuth()
  const isAdmin = profile?.role === 'admin'
  const [users, setUsers] = useState<StudentProfile[]>([])
  const [groups, setGroups] = useState<Group[]>([])
  const [members, setMembers] = useState<GroupMember[]>([])
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)

  const load = useCallback(async () => {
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

  const resetPassword = async (u: StudentProfile) => {
    const pw = prompt(`請輸入 ${u.display_name}（${u.username}）的新密碼（至少 6 個字元）`)
    if (!pw) return
    const { error } = await supabase.rpc('admin_reset_password', { p_user_id: u.id, p_password: pw })
    flash(!error, error ? errText(error) : `已重設 ${u.username} 的密碼`)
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
      <h2>👥 {isAdmin ? '帳號管理' : '學生與群組'}</h2>
      {msg && <p className={msg.ok ? 'success' : 'error'}>{msg.text}</p>}

      {isAdmin && (
        <section className="card">
          <h3>老師帳號（{teachers.length}）</h3>
          <CreateUserForm role="teacher" groups={[]} onDone={(t) => { flash(true, t); load() }} onError={(t) => flash(false, t)} />
          <UserTable
            users={teachers}
            groupsOf={(tid) => {
              const gs = groups.filter((g) => g.teacher_id === tid)
              const gids = new Set(gs.map((g) => g.id))
              const n = students.filter((s) => s.created_by === tid || members.some((m) => m.student_id === s.id && gids.has(m.group_id))).length
              return [`${gs.length} 個群組、${n} 位學生`]
            }}
            groupHeader="班級"
            onReset={resetPassword}
            onDelete={deleteUser}
            onRename={renameUser}
          />
        </section>
      )}

      {isAdmin ? (
        <details className="card history">
          <summary><strong>學生帳號（{students.length}）</strong> <span className="muted small">平常由老師管理；需要時可在這裡重設密碼或刪除</span></summary>
          <UserTable users={students} groupsOf={groupsOf} onReset={resetPassword} onDelete={deleteUser} onRename={renameUser} />
        </details>
      ) : (
      <>
      <GroupsSection
        groups={myGroups}
        members={members}
        students={students}
        showOwner={isAdmin}
        teachers={users}
        onChanged={load}
        onMessage={flash}
      />

      <section className="card">
        <h3>學生帳號（{students.length}）</h3>
        <CreateUserForm role="student" groups={myGroups} onDone={(t) => { flash(true, t); load() }} onError={(t) => flash(false, t)} />
        <BulkCreate groups={myGroups} onDone={load} />
        <UserTable users={students} groupsOf={groupsOf} onReset={resetPassword} onDelete={deleteUser} onRename={renameUser} />
      </section>
      </>
      )}
    </div>
  )
}

function CreateUserForm({
  role, groups, onDone, onError,
}: {
  role: Role
  groups: Group[]
  onDone: (msg: string) => void
  onError: (msg: string) => void
}) {
  const [open, setOpen] = useState(false)
  const [username, setUsername] = useState('')
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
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
    onDone(`已建立${label}帳號 ${username.toLowerCase()}`)
    setUsername('')
    setName('')
    setPassword('')
  }

  if (!open) return <button className="btn" onClick={() => setOpen(true)}>＋ 新增{label}</button>
  return (
    <form className="inline-form" onSubmit={submit}>
      <input placeholder="帳號（英數，例 s001）" value={username} onChange={(e) => setUsername(e.target.value)} required />
      <input placeholder="姓名" value={name} onChange={(e) => setName(e.target.value)} required />
      <input placeholder="密碼（至少 6 字）" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} />
      {role === 'student' && groups.length > 0 && (
        <select value={groupId} onChange={(e) => setGroupId(e.target.value)}>
          <option value="">不加入群組</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
      )}
      <button className="btn primary" disabled={busy}>{busy ? '建立中…' : '建立'}</button>
      <button type="button" className="btn" onClick={() => setOpen(false)}>取消</button>
    </form>
  )
}

function BulkCreate({ groups, onDone }: { groups: Group[]; onDone: () => void }) {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [groupId, setGroupId] = useState('')
  const [busy, setBusy] = useState(false)
  const [log, setLog] = useState<{ ok: boolean; text: string }[]>([])

  const run = async () => {
    const lines = text.split('\n').map((l) => l.trim()).filter(Boolean)
    setBusy(true)
    setLog([])
    const out: { ok: boolean; text: string }[] = []
    for (const line of lines) {
      const [username, name, password] = line.split(/[,，\t]/).map((s) => s?.trim())
      if (!username || !name || !password) {
        out.push({ ok: false, text: `「${line}」格式不對，需要：帳號,姓名,密碼` })
        continue
      }
      const { error } = await supabase.rpc('admin_create_user', {
        p_username: username, p_password: password, p_display_name: name, p_role: 'student',
        p_group_id: groupId || null,
      })
      out.push(error ? { ok: false, text: errText(error) } : { ok: true, text: `${username.toLowerCase()} ${name} 建立完成` })
      setLog([...out])
    }
    setBusy(false)
    onDone()
  }

  if (!open) return <button className="btn" onClick={() => setOpen(true)}>＋ 批次新增學生</button>
  return (
    <div className="bulk">
      <p className="muted">
        每行一位學生，格式：<code>帳號,姓名,密碼</code>（可直接從 Excel 複製三欄貼上）。例如：<br />
        <code>s001,陳小明,abc123</code>
      </p>
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={6} placeholder={'s001,陳小明,abc123\ns002,林小華,abc123'} />
      <div>
        {groups.length > 0 && (
          <select value={groupId} onChange={(e) => setGroupId(e.target.value)}>
            <option value="">不加入群組</option>
            {groups.map((g) => <option key={g.id} value={g.id}>加入：{g.name}</option>)}
          </select>
        )}
        <button className="btn primary" onClick={run} disabled={busy || !text.trim()}>{busy ? '建立中…' : '開始建立'}</button>
        <button className="btn" onClick={() => setOpen(false)}>關閉</button>
      </div>
      {log.length > 0 && (
        <ul className="bulk-log">
          {log.map((l, i) => <li key={i} className={l.ok ? 'ok-text' : 'bad-text'}>{l.ok ? '✓' : '✗'} {l.text}</li>)}
        </ul>
      )}
    </div>
  )
}

function UserTable({
  users, groupsOf, onReset, onDelete, onRename, groupHeader = '群組',
}: {
  users: StudentProfile[]
  groupsOf: (id: string) => (string | undefined)[]
  groupHeader?: string
  onReset: (u: StudentProfile) => void
  onDelete: (u: StudentProfile) => void
  onRename: (u: StudentProfile) => void
}) {
  const [filter, setFilter] = useState('')
  const shown = users.filter((u) => !filter || u.username.includes(filter.toLowerCase()) || u.display_name.includes(filter))
  if (!users.length) return <p className="muted">目前沒有帳號。</p>
  return (
    <>
      {users.length > 8 && <input className="filter" placeholder="搜尋帳號或姓名" value={filter} onChange={(e) => setFilter(e.target.value)} />}
      <table className="data-table">
        <thead>
          <tr><th>帳號</th><th>姓名</th><th>{groupHeader}</th><th>建立時間</th><th></th></tr>
        </thead>
        <tbody>
          {shown.map((u) => (
            <tr key={u.id}>
              <td><code>{u.username}</code></td>
              <td>{u.display_name}</td>
              <td className="muted">{groupsOf(u.id).join('、')}</td>
              <td className="muted">{fmtDate(u.created_at, false)}</td>
              <td className="row-actions">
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

function GroupsSection({
  groups, members, students, teachers, showOwner, onChanged, onMessage,
}: {
  groups: Group[]
  members: GroupMember[]
  students: StudentProfile[]
  teachers: StudentProfile[]
  showOwner: boolean
  onChanged: () => void
  onMessage: (ok: boolean, text: string) => void
}) {
  const { profile } = useAuth()
  const [newName, setNewName] = useState('')
  const [openId, setOpenId] = useState<string | null>(null)
  const [addId, setAddId] = useState('')

  const create = async (e: FormEvent) => {
    e.preventDefault()
    const { error } = await supabase.from('groups').insert({ name: newName.trim(), teacher_id: profile!.id })
    onMessage(!error, error ? errText(error) : `已建立群組「${newName.trim()}」`)
    setNewName('')
    onChanged()
  }
  const rename = async (g: Group) => {
    const name = prompt('新的群組名稱', g.name)
    if (!name || name === g.name) return
    const { error } = await supabase.from('groups').update({ name }).eq('id', g.id)
    onMessage(!error, error ? errText(error) : '已更新群組名稱')
    onChanged()
  }
  const remove = async (g: Group) => {
    if (!confirm(`確定刪除群組「${g.name}」？（學生帳號不會被刪除，但發給這個群組的指派會失去對象）`)) return
    const { error } = await supabase.from('groups').delete().eq('id', g.id)
    onMessage(!error, error ? errText(error) : '已刪除群組')
    onChanged()
  }
  const addMember = async (gid: string) => {
    if (!addId) return
    const { error } = await supabase.from('group_members').insert({ group_id: gid, student_id: addId })
    onMessage(!error, error ? (error.code === '23505' ? '這位學生已經在群組裡' : errText(error)) : '已加入群組')
    setAddId('')
    onChanged()
  }
  const removeMember = async (gid: string, sid: string) => {
    const { error } = await supabase.from('group_members').delete().eq('group_id', gid).eq('student_id', sid)
    onMessage(!error, error ? errText(error) : '已移出群組')
    onChanged()
  }

  return (
    <section className="card">
      <h3>群組（{groups.length}）</h3>
      <form className="inline-form" onSubmit={create}>
        <input placeholder="新群組名稱，例：三年一班" value={newName} onChange={(e) => setNewName(e.target.value)} required />
        <button className="btn primary">建立群組</button>
      </form>
      {groups.map((g) => {
        const mem = members.filter((m) => m.group_id === g.id)
        const isOpen = openId === g.id
        const owner = teachers.find((t) => t.id === g.teacher_id)
        return (
          <div key={g.id} className="group-row">
            <div className="group-head">
              <button className="link-btn strong" onClick={() => setOpenId(isOpen ? null : g.id)}>
                {isOpen ? '▾' : '▸'} {g.name}
              </button>
              <span className="muted">{mem.length} 人{showOwner && owner ? ` · ${owner.display_name}` : ''}</span>
              <span className="row-actions">
                <button className="link-btn" onClick={() => rename(g)}>改名</button>
                <button className="link-btn danger" onClick={() => remove(g)}>刪除</button>
              </span>
            </div>
            {isOpen && (
              <div className="group-body">
                <div className="chips">
                  {mem.map((m) => {
                    const s = students.find((x) => x.id === m.student_id) ?? teachers.find((x) => x.id === m.student_id)
                    return (
                      <span key={m.student_id} className="chip">
                        {s ? `${s.display_name}（${s.username}）` : '（已刪除）'}
                        <button onClick={() => removeMember(g.id, m.student_id)} title="移出群組">×</button>
                      </span>
                    )
                  })}
                  {!mem.length && <span className="muted">還沒有成員</span>}
                </div>
                <div className="inline-form">
                  <select value={addId} onChange={(e) => setAddId(e.target.value)}>
                    <option value="">選擇要加入的學生…</option>
                    {students.filter((s) => !mem.some((m) => m.student_id === s.id)).map((s) => (
                      <option key={s.id} value={s.id}>{s.display_name}（{s.username}）</option>
                    ))}
                  </select>
                  <button className="btn" onClick={() => addMember(g.id)} disabled={!addId}>加入</button>
                </div>
              </div>
            )}
          </div>
        )
      })}
    </section>
  )
}
