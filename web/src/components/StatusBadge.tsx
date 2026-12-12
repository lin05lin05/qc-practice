import { STATUS_LABEL, type ProgressStatus } from '../lib/types'

export default function StatusBadge({ status: raw }: { status: ProgressStatus }) {
  const status = raw === 'io_passed' ? 'completed' : raw // 通過全部測資即視為完成
  return <span className={`status status-${status}`}>{STATUS_LABEL[status]}</span>
}
