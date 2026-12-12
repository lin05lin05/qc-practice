import { STATUS_LABEL, type ProgressStatus, type ReviewStatus } from '../lib/types'

// 狀態標籤：老師批改「需修改」優先顯示；批改通過則顯示「老師已確認」
export default function StatusBadge({ status: raw, review }: { status: ProgressStatus; review?: ReviewStatus }) {
  const status = raw === 'io_passed' ? 'completed' : raw // 通過全部測資即視為完成
  if (review === 'needs_revision') return <span className="status status-needs">需修改</span>
  if (review === 'approved' && status === 'completed') return <span className="status status-approved">✓ 老師已確認</span>
  return <span className={`status status-${status}`}>{STATUS_LABEL[status]}</span>
}
