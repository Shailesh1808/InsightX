import { severityBg } from '../../utils/severity.js'

export default function SeverityBadge({ severity }) {
  if (!severity) return null
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wide ${severityBg(severity)}`}>
      {severity}
    </span>
  )
}
