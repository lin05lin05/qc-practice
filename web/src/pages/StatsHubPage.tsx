import { Link, useSearchParams } from 'react-router-dom'
import StatsPage from './StatsPage'
import ReviewListPage from './ReviewListPage'
import ItsResultsPage from './ItsResultsPage'

const TABS = [
  { key: '', label: 'TQC 進度統計' },
  { key: 'review', label: 'TQC 批改' },
  { key: 'its', label: 'ITS 成績' },
] as const

// 學習紀錄：TQC 統計、批改、ITS 成績整合在同一頁（分頁籤）
export default function StatsHubPage() {
  const [params] = useSearchParams()
  const tab = params.get('tab') ?? ''
  return (
    <>
      <div className="page hub-tabs-wrap">
        <div className="seg hub-tabs">
          {TABS.map((t) => (
            <Link key={t.key} to={t.key ? `/stats?tab=${t.key}` : '/stats'} className={tab === t.key ? 'on' : ''}>{t.label}</Link>
          ))}
        </div>
      </div>
      {tab === 'review' ? <ReviewListPage /> : tab === 'its' ? <ItsResultsPage /> : <StatsPage key="stats" />}
    </>
  )
}
