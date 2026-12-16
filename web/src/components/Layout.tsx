import { LangToggle } from '../i18n'
import { useEffect, useState } from 'react'
import { Link, Outlet, useLocation } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import ReportButton from './ReportButton'
import { useAuth } from '../lib/auth'
import Mascot from './Mascot'

const ROLE_LABEL = { student: '學生', teacher: '老師', admin: '管理員' } as const

interface Item { to: string; label: string; badge?: number; exact?: boolean }
interface Group { title?: string; items: Item[] }

// 側邊列表導覽：依相關性分組
function menu(role: 'student' | 'teacher' | 'admin', openReports: number): Group[] {
  if (role === 'student')
    return [
      { items: [{ to: '/', label: '🏠 首頁', exact: true }] },
      { title: 'TQC 實戰工坊', items: [{ to: '/tqc', label: '我的上機任務', exact: true }, { to: '/tqc/exams', label: '📝 考試專區' }] },
      { title: 'ITS 觀念挑戰題', items: [{ to: '/its', label: '指派與單元練習', exact: true }, { to: '/its/exams', label: '模擬試題' }] },
      { items: [{ to: '/reports', label: '💬 我的回報' }] },
    ]
  if (role === 'teacher')
    return [
      { title: 'TQC 實戰題', items: [{ to: '/', label: '題庫', exact: true }, { to: '/assign', label: '指派題目' }, { to: '/tqc/exams', label: '📝 考試專區' }] },
      { title: 'ITS 觀念題', items: [{ to: '/its', label: '題目預覽', exact: true }, { to: '/its/exams', label: '模擬試題' }, { to: '/its/assign', label: '指派題目' }] },
      { title: '學習紀錄', items: [
        { to: '/stats', label: 'TQC 進度統計', exact: true },
        { to: '/stats?tab=its', label: 'ITS 成績' },
      ] },
      { title: '班級', items: [{ to: '/users', label: '班級與學生帳號' }] },
      { items: [{ to: '/reports', label: '💬 我的回報' }] },
    ]
  return [
    { items: [{ to: '/', label: '總覽', exact: true }] },
    { title: 'TQC 實戰題', items: [{ to: '/bank', label: '題庫' }, { to: '/tqc/exams', label: '📝 考試專區' }] },
    { title: 'ITS 觀念題', items: [{ to: '/its', label: '題目預覽', exact: true }, { to: '/its/exams', label: '模擬試題' }] },
    { title: '題庫管理', items: [{ to: '/admin/import', label: '匯入題庫' }, { to: '/admin/its', label: '修改 ITS 題目' }] },
    { title: '管理', items: [{ to: '/admin/reports', label: '問題回報', badge: openReports }, { to: '/users', label: '帳號管理' }] },
  ]
}

export default function Layout() {
  const { profile, signOut } = useAuth()
  const loc = useLocation()
  const [openReports, setOpenReports] = useState(0)
  const [menuOpen, setMenuOpen] = useState(false)
  // 管理員：導覽顯示待處理的回報數
  useEffect(() => {
    if (profile?.role !== 'admin') return
    supabase.from('reports').select('id').eq('status', 'open').then(({ data }) => setOpenReports(data?.length ?? 0))
  }, [profile, loc.pathname])
  useEffect(() => setMenuOpen(false), [loc.pathname, loc.search])
  if (!profile) return null

  const isActive = (it: Item) => {
    const [path, query] = it.to.split('?')
    const tab = new URLSearchParams(loc.search).get('tab')
    const wantTab = query ? new URLSearchParams(query).get('tab') : null
    if (path === '/stats') return loc.pathname === '/stats' && tab === wantTab
    if (it.exact) return loc.pathname === path
    return loc.pathname === path || loc.pathname.startsWith(path + '/')
  }

  return (
    <div className="app with-side">
      <header className="topbar">
        <button className={`menu-toggle ${menuOpen ? 'on' : ''}`} onClick={() => setMenuOpen(!menuOpen)} aria-label="選單" title="選單">
          <span /><span /><span />
        </button>
        <Link to="/" className="brand">
          <Mascot size={36} mood="happy" />
          <span className="brand-name">程式訓練基地</span>
        </Link>
        <span className="who">
          {profile.display_name}
          <span className={`role-tag role-${profile.role}`}>{ROLE_LABEL[profile.role]}</span>
        </span>
        <LangToggle />
        <button className="link-btn logout" onClick={signOut}>登出</button>
      </header>
      <div className="shell">
        {menuOpen && <div className="side-backdrop" onClick={() => setMenuOpen(false)} />}
        <nav className={`side ${menuOpen ? 'open' : ''}`} aria-hidden={!menuOpen}>
          {menu(profile.role, openReports).map((g, i) => (
            <div key={i} className="side-group">
              {g.title && <div className="side-title">{g.title}</div>}
              <ul>
                {g.items.map((it) => (
                  <li key={it.to}>
                    <Link to={it.to} className={isActive(it) ? 'active' : ''}>
                      {it.label}
                      {!!it.badge && <span className="nav-badge">{it.badge}</span>}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
        <main>
          <Outlet />
        </main>
      </div>
      <ReportButton />
    </div>
  )
}
