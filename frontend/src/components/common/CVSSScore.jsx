import { severityColor } from '../../utils/severity.js'

export default function CVSSScore({ score, severity, size = 'md' }) {
  const color = severityColor(severity)
  const sizeClass = size === 'lg' ? 'text-3xl' : size === 'sm' ? 'text-base' : 'text-xl'
  return (
    <span
      className={`font-mono font-bold ${sizeClass}`}
      style={{ color }}
    >
      {typeof score === 'number' ? score.toFixed(1) : score}
    </span>
  )
}
