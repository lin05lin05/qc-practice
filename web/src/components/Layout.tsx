import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'

const ROLE_LABEL = { student: '學生', teacher: '老師', admin: '管理員' } as const

export default function Layout() {
  const { profile, signOut } = useAuth()
  if (!profile) return null
  const isStaff = profile.role !== 'student'
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">TQC</span>
          <span className="brand-name">程式練習平台</span>
          <span className="who">
            {profile.display_name}
            <span className={`role-tag role-${profile.role}`}>{ROLE_LABEL[profile.role]}</span>
          </span>
        </div>
        <nav>
          <NavLink to="/" end>
            {isStaff ? '題庫' : '我的任務'}
          </NavLink>
          {isStaff && <NavLink to="/assign">指派</NavLink>}
          {isStaff && <NavLink to="/review">批改</NavLink>}
          {isStaff && <NavLink to="/stats">統計</NavLink>}
          {isStaff && <NavLink to="/users">{profile.role === 'admin' ? '帳號與群組' : '學生與群組'}</NavLink>}
          {profile.role === 'admin' && <NavLink to="/admin/import">匯入題庫</NavLink>}
          <button className="link-btn" onClick={signOut}>
            登出
          </button>
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  )
}
