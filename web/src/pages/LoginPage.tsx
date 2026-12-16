import { LangToggle } from '../i18n'
import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import Mascot from '../components/Mascot'

export default function LoginPage() {
  const { session, signIn } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (session) return <Navigate to="/" replace />

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError(await signIn(username, password))
    setBusy(false)
  }

  return (
    <div className="login-wrap">
      <div className="login-lang"><LangToggle /></div>
      <form className="card login-card" onSubmit={submit}>
        <Mascot size={110} mood={error ? 'think' : 'normal'} className="login-mascot" />
        <h1 className="site-title">程式訓練基地</h1>
        <p className="muted site-sub">TQC 實戰工坊 ・ ITS 觀念挑戰題</p>
        <label>
          帳號
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
        </label>
        <label>
          密碼
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </label>
        {error && <p className="error">{error}</p>}
        <button className="btn primary" disabled={busy}>
          {busy ? '登入中…' : '登入'}
        </button>
        <p className="hint">帳號由老師或管理員建立，忘記密碼請找老師重設。</p>
      </form>
    </div>
  )
}
