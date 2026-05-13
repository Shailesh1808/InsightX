import { formatDistanceToNow, parseISO, format, isValid } from 'date-fns'

export function timeAgo(dateStr) {
  if (!dateStr) return ''
  try {
    const d = typeof dateStr === 'string' ? parseISO(dateStr) : new Date(dateStr)
    if (!isValid(d)) return dateStr
    return formatDistanceToNow(d, { addSuffix: true })
  } catch {
    return dateStr
  }
}

export function shortDate(dateStr) {
  if (!dateStr) return ''
  try {
    const d = typeof dateStr === 'string' ? parseISO(dateStr) : new Date(dateStr)
    if (!isValid(d)) return dateStr
    return format(d, 'MMM d, yyyy')
  } catch {
    return dateStr
  }
}

export function pipelineAge(dateStr) {
  if (!dateStr) return null
  try {
    const d = parseISO(dateStr)
    if (!isValid(d)) return null
    const diffMs = Date.now() - d.getTime()
    return diffMs / 1000 / 60 / 60
  } catch {
    return null
  }
}
