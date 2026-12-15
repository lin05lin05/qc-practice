import { HashRouter, Navigate, Route, Routes, useParams } from 'react-router-dom'
import type { ReactNode } from 'react'
import { AuthProvider, useAuth } from './lib/auth'
import { supabaseConfigured } from './lib/supabase'
import type { Role } from './lib/types'
import Layout from './components/Layout'
import LoginPage from './pages/LoginPage'
import BankPage from './pages/BankPage'
import QuestionPage from './pages/QuestionPage'
import AdminImportPage from './pages/AdminImportPage'
import TasksPage from './pages/TasksPage'
import StudentHomePage from './pages/StudentHomePage'
import MyReportsPage from './pages/MyReportsPage'
import UsersPage from './pages/UsersPage'
import AssignPage from './pages/AssignPage'
import ReviewPage from './pages/ReviewPage'
import StatsHubPage from './pages/StatsHubPage'
import ItsExamsPage from './pages/ItsExamsPage'
import ItsAssignPage from './pages/ItsAssignPage'
import AdminOverviewPage from './pages/AdminOverviewPage'
import AdminReportsPage from './pages/AdminReportsPage'
import AdminQuestionEditPage from './pages/AdminQuestionEditPage'
import ItsHomePage from './pages/ItsHomePage'
import ItsQuizPage from './pages/ItsQuizPage'
import ItsAttemptPage from './pages/ItsAttemptPage'
import ItsAdminPage from './pages/ItsAdminPage'
import TqcExamsPage from './pages/TqcExamsPage'
import TqcExamPage from './pages/TqcExamPage'

function RequireAuth({ roles, children }: { roles?: Role[]; children: ReactNode }) {
  const { session, profile, profileError, loading, signOut } = useAuth()
  if (loading) return <div className="center-msg">載入中…</div>
  if (!session) return <Navigate to="/login" replace />
  if (!profile)
    return (
      <div className="center-msg">
        <p>讀不到這個帳號的個人資料（profiles），請聯絡管理員。</p>
        {profileError && <p className="error">錯誤訊息：{profileError}</p>}
        <button className="btn" onClick={signOut}>登出</button>
      </div>
    )
  if (roles && !roles.includes(profile.role)) return <Navigate to="/" replace />
  return <>{children}</>
}

// 換題目時整個頁面重新掛載，避免上一題的狀態（展開的解答、執行結果）殘留
function QuestionRoute() {
  const { code } = useParams()
  return <QuestionPage key={code} />
}

function TqcExamQuestionRoute() {
  const { id, code } = useParams()
  return <QuestionPage key={`${id}-${code}`} examId={id} />
}

function ItsExamRoute() {
  const { code } = useParams()
  return <ItsQuizPage key={'m' + code} exam />
}

function ItsQuizRoute() {
  const { code } = useParams()
  return <ItsQuizPage key={code} />
}

// 首頁依角色不同：學生看自己的任務，老師／管理員看題庫
function Home() {
  const { profile } = useAuth()
  if (profile?.role === 'student') return <StudentHomePage />
  if (profile?.role === 'admin') return <AdminOverviewPage />
  return <BankPage />
}

export default function App() {
  if (!supabaseConfigured) {
    return (
      <div className="center-msg">
        <h2>尚未設定 Supabase</h2>
        <p>請把 <code>.env.example</code> 複製成 <code>.env.local</code>，填入專案網址與 anon key 後重新啟動。</p>
      </div>
    )
  }
  return (
    <AuthProvider>
      <HashRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <RequireAuth>
                <Layout />
              </RequireAuth>
            }
          >
            <Route path="/" element={<Home />} />
            <Route path="/bank" element={<BankPage />} />
            <Route
              path="/assign"
              element={
                <RequireAuth roles={['teacher', 'admin']}>
                  <AssignPage />
                </RequireAuth>
              }
            />
            <Route
              path="/review"
              element={
                <Navigate to="/stats" replace />
              }
            />
            <Route
              path="/review/:studentId/:code"
              element={
                <RequireAuth roles={['teacher', 'admin']}>
                  <ReviewPage />
                </RequireAuth>
              }
            />
            <Route
              path="/stats"
              element={
                <RequireAuth roles={['teacher', 'admin']}>
                  <StatsHubPage />
                </RequireAuth>
              }
            />
            <Route
              path="/users"
              element={
                <RequireAuth roles={['teacher', 'admin']}>
                  <UsersPage />
                </RequireAuth>
              }
            />
            <Route path="/tqc" element={<RequireAuth roles={['student']}><TasksPage /></RequireAuth>} />
            <Route path="/reports" element={<RequireAuth roles={['student', 'teacher']}><MyReportsPage /></RequireAuth>} />
            <Route path="/q/:code" element={<QuestionRoute />} />
            <Route path="/tqc/exams" element={<TqcExamsPage />} />
            <Route path="/tqc/exam/:id" element={<TqcExamPage />} />
            <Route path="/tqc/exam/:id/q/:code" element={<TqcExamQuestionRoute />} />
            <Route path="/its" element={<ItsHomePage />} />
            <Route path="/its/s/:code" element={<ItsQuizRoute />} />
            <Route path="/its/retry" element={<RequireAuth roles={['student']}><ItsQuizPage retry /></RequireAuth>} />
            <Route path="/its/a/:id" element={<ItsAttemptPage />} />
            <Route path="/its/results" element={<Navigate to="/stats?tab=its" replace />} />
            <Route path="/its/exams" element={<ItsExamsPage />} />
            <Route path="/its/m/:code" element={<ItsExamRoute />} />
            <Route path="/its/assign" element={<RequireAuth roles={['teacher', 'admin']}><ItsAssignPage /></RequireAuth>} />
            <Route path="/admin/its" element={<RequireAuth roles={['admin']}><ItsAdminPage /></RequireAuth>} />
            <Route
              path="/admin/reports"
              element={
                <RequireAuth roles={['admin']}>
                  <AdminReportsPage />
                </RequireAuth>
              }
            />
            <Route
              path="/admin/q/:code"
              element={
                <RequireAuth roles={['admin']}>
                  <AdminQuestionEditPage />
                </RequireAuth>
              }
            />
            <Route
              path="/admin/import"
              element={
                <RequireAuth roles={['admin']}>
                  <AdminImportPage />
                </RequireAuth>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </HashRouter>
    </AuthProvider>
  )
}
