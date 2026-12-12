import { useState } from 'react'
import { copyText, credMessage, exportCredExcel, printCards, type Credential } from '../lib/credentials'

// 本次建立或重設的帳號密碼清單：下載 Excel、列印帳號卡、複製訊息（例如貼到 LINE 傳給學生）
export default function CredentialsPanel({ creds, onClear }: { creds: Credential[]; onClear: () => void }) {
  const [copied, setCopied] = useState<string | null>(null)
  const [sel, setSel] = useState<Set<string>>(new Set())
  if (!creds.length) return null

  const copy = async (key: string, text: string) => {
    if (await copyText(text)) {
      setCopied(key)
      setTimeout(() => setCopied(null), 1500)
    }
  }

  return (
    <section className="card cred-panel">
      <div className="tasks-head">
        <h3 style={{ margin: 0 }}>🔑 帳號密碼清單（{creds.length}）</h3>
        <span className="inline-form">
          <button className="btn small" onClick={() => exportCredExcel(creds)}>⬇ 下載 Excel</button>
          <button className="btn small" onClick={() => printCards(creds) || alert('瀏覽器擋住了新視窗，請允許彈出視窗後再試一次')}>🖨 列印帳號卡</button>
          <button className="btn small" onClick={() => copy('all', creds.map(credMessage).join('\n\n────────\n\n'))}>
            {copied === 'all' ? '✓ 已複製' : '📋 複製全部訊息'}
          </button>
        </span>
      </div>
      <p className="warn-text small">可以下載 Excel、列印帳號卡，或複製訊息直接貼到 LINE 傳給學生。班級的統一密碼隨時可以在班級卡片按「一鍵輸出帳密」再拿到；個別產生的隨機密碼只會在這裡顯示一次。</p>
      <div className="inline-form">
        <button className="btn small" onClick={() => setSel(sel.size === creds.length ? new Set() : new Set(creds.map((c) => c.username)))}>{sel.size === creds.length ? '取消全選' : '☑ 全選'}</button>
        {sel.size > 0 && (
          <button className="btn small primary" onClick={() => copy('sel', creds.filter((c) => sel.has(c.username)).map(credMessage).join('\n\n────────\n\n'))}>
            {copied === 'sel' ? '✓ 已複製，可直接貼上傳送' : `📋 複製已選 ${sel.size} 位的訊息`}
          </button>
        )}
      </div>
      <table className="data-table">
        <thead><tr><th className="w-check"><input type="checkbox" title="全選" checked={creds.length > 0 && creds.every((c) => sel.has(c.username))} onChange={(e) => setSel(e.target.checked ? new Set(creds.map((c) => c.username)) : new Set())} /></th><th>身分</th><th>姓名</th><th>帳號</th><th>密碼</th><th>班級</th><th></th></tr></thead>
        <tbody>
          {creds.map((c) => (
            <tr key={c.username}>
              <td className="w-check"><input type="checkbox" checked={sel.has(c.username)} onChange={() => { const n = new Set(sel); if (n.has(c.username)) n.delete(c.username); else n.add(c.username); setSel(n) }} /></td>
              <td className="muted small">{c.role === 'teacher' ? '老師' : '學生'}</td>
              <td>{c.name}</td>
              <td><code>{c.username}</code></td>
              <td><code className="pw">{c.password}</code></td>
              <td className="muted small">{c.group ?? ''}</td>
              <td className="right">
                <button className="link-btn small" onClick={() => copy(c.username, credMessage(c))}>
                  {copied === c.username ? '✓ 已複製' : '複製訊息'}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="link-btn small" onClick={() => { if (confirm('清除後就看不到這些密碼了，確定已經下載或傳送了嗎？')) onClear() }}>清除這份清單</button>
    </section>
  )
}
