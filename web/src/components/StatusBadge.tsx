import { STATUS_LABEL, type ProgressStatus } from '../lib/types'

export default function StatusBadge({ status }: { status: ProgressStatus }) {
  return <span className={`status status-${status}`}>{STATUS_LABEL[status]}</span>
}
