import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import ReportButton from './ReportButton'
import { useAuth } from '../lib/auth'
import Mascot from './Mascot'

const ROLE_LABEL = { student: '學生', teacher: '老師', admin: '管理員' } as const

export default function Layout() {
  const { profile, signOut } = useAuth()
  const loc = useLocation()
  const [openReports, setOpenReports] = useState(0)
  // 管理員：導覽列顯示待處理的回報數
  useEffect(() => {
    if (profile?.role !== 'admin') return
    supabase.from('reports').select('id').eq('status', 'open').then(({ data }) => setOpenReports(data?.length ?? 0))
  }, [profile, loc.pathname])
  if (!profile) return null
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <Mascot size={36} mood="happy" />
          <span className="brand-name">糰糰程式島</span>
          <span className="who">
            {profile.display_name}
            <span className={`role-tag role-${profile.role}`}>{ROLE_LABEL[profile.role]}</span>
          </span>
        </div>
        <nav>
          {profile.role === 'student' && (
            <>
              <NavLink to="/" end>🔨 TQC 實戰工坊</NavLink>
              <NavLink to="/its">🍡 ITS 觀念糰子鋪</NavLink>
            </>
          )}
          {profile.role === 'teacher' && (
            <>
              <NavLink to="/" end>TQC 題庫</NavLink>
              <NavLink to="/assign">指派</NavLink>
              <NavLink to="/review">批改</NavLink>
              <NavLink to="/stats">統計</NavLink>
              <NavLink to="/its/results">🍡 ITS 成績</NavLink>
              <NavLink to="/users">學生與群組</NavLink>
            </>
          )}
          {profile.role === 'admin' && (
            <>
              <NavLink to="/" end>總覽</NavLink>
              <NavLink to="/bank">TQC 題庫</NavLink>
              <NavLink to="/admin/its">ITS 題庫</NavLink>
              <NavLink to="/admin/reports">問題回報{openReports > 0 && <span className="nav-badge">{openReports}</span>}</NavLink>
              <NavLink to="/users">帳號管理</NavLink>
              <NavLink to="/admin/import">匯入題庫</NavLink>
            </>
          )}
          <button className="link-btn" onClick={signOut}>
            登出
          </button>
        </nav>
      </header>
      <main>
        <Outlet />
      </main>
      <ReportButton />
    </div>
  )
}
