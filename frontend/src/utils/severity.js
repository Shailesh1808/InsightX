export const SEVERITY_COLORS = {
  CRITICAL: '#DC2626',
  HIGH: '#EA580C',
  MEDIUM: '#CA8A04',
  LOW: '#2563EB',
}

export const SEVERITY_BG = {
  CRITICAL: 'bg-red-100 text-red-700',
  HIGH: 'bg-orange-100 text-orange-700',
  MEDIUM: 'bg-yellow-100 text-yellow-700',
  LOW: 'bg-blue-100 text-blue-700',
}

export const SEVERITY_BORDER = {
  CRITICAL: 'border-red-600',
  HIGH: 'border-orange-600',
  MEDIUM: 'border-yellow-600',
  LOW: 'border-blue-600',
}

export const severityColor = (s) => SEVERITY_COLORS[s] || '#94a3b8'
export const severityBg = (s) => SEVERITY_BG[s] || 'bg-gray-100 text-gray-600'
export const severityBorder = (s) => SEVERITY_BORDER[s] || 'border-gray-300'
