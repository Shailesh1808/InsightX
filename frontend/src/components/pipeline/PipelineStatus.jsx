import { usePipeline } from '../../hooks/usePipeline.js'
import { pipelineAge, timeAgo } from '../../utils/dates.js'

export default function PipelineStatus() {
  const { data } = usePipeline()
  const lastRun = data?.last_run

  let dotColor = 'bg-gray-300'
  let label = 'Never run'

  if (lastRun?.finished_at) {
    const ageHours = pipelineAge(lastRun.finished_at)
    if (lastRun.status === 'failed') {
      dotColor = 'bg-red-500'
      label = 'Pipeline failed'
    } else if (ageHours !== null && ageHours < 1) {
      dotColor = 'bg-green-500'
      label = `Updated ${timeAgo(lastRun.finished_at)}`
    } else if (ageHours !== null && ageHours < 24) {
      dotColor = 'bg-yellow-500'
      label = `Updated ${timeAgo(lastRun.finished_at)}`
    } else {
      dotColor = 'bg-red-500'
      label = `Updated ${timeAgo(lastRun.finished_at)}`
    }
  } else if (lastRun?.status === 'running') {
    dotColor = 'bg-blue-500 animate-pulse'
    label = 'Running...'
  }

  return (
    <div className="flex items-center gap-2 px-3 py-2">
      <span className={`w-2 h-2 rounded-full flex-shrink-0 ${dotColor}`} />
      <span className="text-xs text-gray-500 truncate">{label}</span>
    </div>
  )
}
