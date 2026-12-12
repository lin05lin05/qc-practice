import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import type { Question, Unit } from '../lib/types'

// 題庫瀏覽：老師／管理員看到全部；學生只會看到被指派的題目（由資料庫權限過濾）
export default function BankPage() {
  const { profile } = useAuth()
  const nav = useNavigate()
  const [units, setUnits] = useState<Unit[]>([])
  const [questions, setQuestions] = useState<Question[]>([])
  const [open, setOpen] = useState<Record<string, boolean>>({})
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      supabase.from('units').select('*').order('sort_order'),
      supabase.from('questions').select('id, unit_id, code, title, sort_order, io_mode').order('sort_order'),
    ]).then(([u, q]) => {
      setUnits((u.data as Unit[]) ?? [])
      setQuestions((q.data as Question[]) ?? [])
      setLoading(false)
    })
  }, [])

  if (loading) return <div className="center-msg">載入題庫中…</div>

  const isStaff = profile?.role !== 'student'
  const visibleUnits = units.filter((u) => questions.some((q) => q.unit_id === u.id))

  if (!visibleUnits.length) {
    return (
      <div className="center-msg">
        {isStaff ? (
          <>
            題庫還是空的。
            {profile?.role === 'admin' && (
              <>
                {' '}
                到 <Link to="/admin/import">匯入題庫</Link> 載入題目。
              </>
            )}
          </>
        ) : (
          '老師還沒有指派題目給你。'
        )}
      </div>
    )
  }

  return (
    <div className="page">
      <h2>{isStaff ? '📖 題庫' : '我的題目'}</h2>
      {visibleUnits.map((u) => {
        const qs = questions.filter((q) => q.unit_id === u.id)
        const isOpen = open[u.id] ?? visibleUnits.length === 1
        return (
          <section key={u.id} className="card unit-card">
            <button className="unit-head" onClick={() => setOpen({ ...open, [u.id]: !isOpen })}>
              <span className="unit-code">{u.code}</span>
              <span className="unit-title">{u.title}</span>
              <span className="muted">{qs.length} 題</span>
              <span className="chev">{isOpen ? '▾' : '▸'}</span>
            </button>
            {isOpen && (
              <ul className="q-list">
                {qs.map((q) => (
                  <li key={q.id}>
                    <Link to={`/q/${q.code}`}>
                      <span className="q-code">{q.code}</span>
                      <span className="grow">{q.title}</span>
                      {q.io_mode === 'interactive' && <span className="tag">互動式輸入</span>}
                      {profile?.role === 'admin' && (
                        <span className="edit-mini" onClick={(e) => { e.preventDefault(); nav(`/admin/q/${q.code}`) }} title="修改題目">✏️</span>
                      )}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )
      })}
    </div>
  )
}
