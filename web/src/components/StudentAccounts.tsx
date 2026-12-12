import { useEffect, useMemo, useState } from 'react'
import { supabase } from '../lib/supabase'
import { errText, fmtDate } from '../lib/format'
import type { Group, GroupMember, StudentProfile } from '../lib/types'
import { copyText, credMessage, exportCredExcel, genPassword, printCards, type Credential } from '../lib/credentials'

interface Props {
  students: StudentProfile[]
  groups: Group[]
  members: GroupMember[]
  classFilter: string
  onClassFilter: (id: string) => void
  onChanged: () => void
  onMessage: (ok: boolean, text: string) => void
}

interface Draft { username: string; name: string; password: string }

// 帳號密碼清單：每位學生的帳號、姓名、密碼都看得到，可以複製訊息、全選、編輯、刪除、匯出
export default function StudentAccounts({ students, groups, members, classFilter, onClassFilter, onChanged, onMessage }: Props) {
  const [secrets, setSecrets] = useState<Map<string, string>>(new Map())
  const [sel, setSel] = useState<Set<string>>(new Set())
  const [search, setSearch] = useState('')
  const [editing, setEditing] = useState<string | null>(null)
  const [draft, setDraft] = useState<Draft>({ username: '', name: '', password: '' })
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState<string | null>(null)

  const loadSecrets = async () => {
    const { data } = await supabase.from('student_secrets').select('student_id, password')
    setSecrets(new Map(((data as { student_id: string; password: string }[]) ?? []).map((r) => [r.student_id, r.password])))
  }
  useEffect(() => { loadSecrets() }, [students.length])

  const classOf = (sid: string) => groups.filter((g) => members.some((m) => m.group_id === g.id && m.student_id === sid)).map((g) => g.name).join('、')
  const shown = useMemo(() => students
    .filter((s) => !classFilter || members.some((m) => m.group_id === classFilter && m.student_id === s.id))
    .filter((s) => !search || s.username.includes(search.toLowerCase()) || s.display_name.includes(search))
    .sort((a, b) => a.username.localeCompare(b.username, undefined, { numeric: true })), [students, members, classFilter, search])

  const cred = (s: StudentProfile): Credential | null => {
    const pw = secrets.get(s.id)
    return pw ? { username: s.username, name: s.display_name, password: pw, role: 'student', group: classOf(s.id) || undefined } : null
  }
  const picked = shown.filter((s) => sel.has(s.id))
  const allOn = shown.length > 0 && shown.every((s) => sel.has(s.id))

  const copy = async (key: string, list: StudentProfile[]) => {
    const creds = list.map(cred).filter((c): c is Credential => !!c)
    if (!creds.length) return onMessage(false, '這些帳號還沒有記錄密碼，請按「編輯」設定一組新密碼')
    if (await copyText(creds.map(credMessage).join('\n\n────────\n\n'))) {
      setCopied(key)
      setTimeout(() => setCopied(null), 2000)
      if (creds.length < list.length) onMessage(false, `已複製 ${creds.length} 位；${list.length - creds.length} 位還沒有記錄密碼，請按「編輯」設定新密碼`)
    }
  }

  const startEdit = (s: StudentProfile) => {
    setEditing(s.id)
    setDraft({ username: s.username, name: s.display_name, password: secrets.get(s.id) ?? '' })
  }

  const save = async (s: StudentProfile) => {
    const username = draft.username.trim().toLowerCase()
    const name = draft.name.trim()
    const password = draft.password.trim()
    if (!name) return onMessage(false, '姓名不能空白')
    if (password && password.length < 6) return onMessage(false, '密碼至少 6 個字元')
    setBusy(true)
    try {
      if (username !== s.username) {
        const { error } = await supabase.rpc('admin_update_username', { p_user_id: s.id, p_username: username })
        if (error) throw error
      }
      if (name !== s.display_name) {
        const { error } = await supabase.rpc('admin_update_name', { p_user_id: s.id, p_display_name: name })
        if (error) throw error
      }
      if (password && password !== secrets.get(s.id)) {
        const { error } = await supabase.rpc('admin_reset_password', { p_user_id: s.id, p_password: password })
        if (error) throw error
        const e2 = (await supabase.from('student_secrets').upsert({ student_id: s.id, password, updated_at: new Date().toISOString() })).error
        if (e2) throw e2
      }
      setEditing(null)
      onMessage(true, `已更新 ${username}`)
      await loadSecrets()
      onChanged()
    } catch (e) {
      onMessage(false, errText(e as { message?: string }))
    } finally {
      setBusy(false)
    }
  }

  const remove = async (list: StudentProfile[]) => {
    if (!list.length) return
    const names = list.length === 1 ? `${list[0].display_name}（${list[0].username}）` : `這 ${list.length} 位學生`
    if (!confirm(`確定刪除${names}？他們的提交、進度、ITS 作答等紀錄都會一起刪除，無法復原。`)) return
    setBusy(true)
    let fail = ''
    for (const s of list) {
      const { error } = await supabase.rpc('admin_delete_user', { p_user_id: s.id })
      if (error) fail = errText(error)
    }
    setBusy(false)
    setSel(new Set())
    onMessage(!fail, fail || `已刪除 ${list.length} 位學生與相關紀錄`)
    onChanged()
  }

  const target = picked.length ? picked : shown
  const targetCreds = () => target.map(cred).filter((c): c is Credential => !!c)

  return (
    <section className="card cred-panel">
      <div className="tasks-head">
        <h3 style={{ margin: 0 }}>🔑 帳號密碼清單（{shown.length}）</h3>
        <span className="inline-form">
          <button className="btn small" onClick={() => exportCredExcel(targetCreds())} disabled={!shown.length}>⬇ 下載 Excel{picked.length ? `（已選 ${picked.length}）` : ''}</button>
          <button className="btn small" onClick={() => printCards(targetCreds()) || alert('瀏覽器擋住了新視窗，請允許彈出視窗後再試一次')} disabled={!shown.length}>🖨 列印帳號卡{picked.length ? `（已選 ${picked.length}）` : ''}</button>
        </span>
      </div>
      <div className="inline-form">
        <select value={classFilter} onChange={(e) => { onClassFilter(e.target.value); setSel(new Set()) }}>
          <option value="">全部班級</option>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
        </select>
        <input className="filter" placeholder="搜尋帳號或姓名" value={search} onChange={(e) => setSearch(e.target.value)} />
        <button className="btn small" onClick={() => setSel(allOn ? new Set() : new Set(shown.map((s) => s.id)))} disabled={!shown.length}>{allOn ? '取消全選' : '☑ 全選'}</button>
        {picked.length > 0 && (
          <>
            <button className="btn small primary" onClick={() => copy('sel', picked)}>{copied === 'sel' ? '✓ 已複製，可直接貼上傳送' : `📋 複製已選 ${picked.length} 位的訊息`}</button>
            <button className="btn small danger-btn" onClick={() => remove(picked)} disabled={busy}>刪除已選</button>
          </>
        )}
      </div>
      {!shown.length ? <p className="muted">還沒有學生帳號，請在上方建立班級或新增學生。</p> : (
        <table className="data-table acct-table">
          <thead>
            <tr>
              <th className="w-check"><input type="checkbox" title="全選" checked={allOn} onChange={() => setSel(allOn ? new Set() : new Set(shown.map((s) => s.id)))} /></th>
              <th>帳號</th><th>姓名</th><th>密碼</th><th>班級</th><th>建立</th><th></th>
            </tr>
          </thead>
          <tbody>
            {shown.map((s) => editing === s.id ? (
              <tr key={s.id} className="editing">
                <td className="w-check" />
                <td><input value={draft.username} onChange={(e) => setDraft({ ...draft, username: e.target.value })} aria-label="帳號" /></td>
                <td><input value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} aria-label="姓名" /></td>
                <td>
                  <span className="pw-field">
                    <input value={draft.password} onChange={(e) => setDraft({ ...draft, password: e.target.value })} placeholder="不改就留空" aria-label="密碼" />
                    <button type="button" className="btn small" onClick={() => setDraft({ ...draft, password: genPassword() })} title="產生新密碼">🎲</button>
                  </span>
                </td>
                <td className="muted small">{classOf(s.id)}</td>
                <td />
                <td className="row-actions">
                  <button className="btn small primary" onClick={() => save(s)} disabled={busy}>{busy ? '儲存中…' : '儲存'}</button>
                  <button className="link-btn" onClick={() => setEditing(null)}>取消</button>
                </td>
              </tr>
            ) : (
              <tr key={s.id}>
                <td className="w-check"><input type="checkbox" checked={sel.has(s.id)} onChange={() => { const n = new Set(sel); if (n.has(s.id)) n.delete(s.id); else n.add(s.id); setSel(n) }} /></td>
                <td><code>{s.username}</code></td>
                <td>{s.display_name}</td>
                <td>{secrets.get(s.id) ? <code className="pw">{secrets.get(s.id)}</code> : <span className="muted small">未記錄，請編輯設定</span>}</td>
                <td className="muted small">{classOf(s.id)}</td>
                <td className="muted small">{fmtDate(s.created_at, false)}</td>
                <td className="row-actions">
                  <button className="link-btn" onClick={() => copy(s.id, [s])}>{copied === s.id ? '✓ 已複製' : '複製訊息'}</button>
                  <button className="link-btn" onClick={() => startEdit(s)}>編輯</button>
                  <button className="link-btn danger" onClick={() => remove([s])}>刪除</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <p className="muted small">密碼只有你（和管理員）看得到，學生看不到別人的密碼。「複製訊息」會複製網址＋帳號＋密碼，可以直接貼到 LINE 傳給學生。</p>
    </section>
  )
}
