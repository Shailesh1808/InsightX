import { useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useReports } from '../../hooks/useReports.js'
import ReportCard from './ReportCard.jsx'
import SkeletonCard from './SkeletonCard.jsx'

export default function ReportFeed({ filters }) {
  const [page, setPage] = useState(1)
  const params = { page, per_page: 20, ...filters }

  const { data, isLoading, error } = useReports(params)

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-sm text-red-600">
        Failed to load reports. Please refresh.
      </div>
    )
  }

  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 8 }).map((_, i) => <SkeletonCard key={i} />)}
      </div>
    )
  }

  const reports = data?.reports || []
  const total = data?.total || 0
  const pages = data?.pages || 1

  if (reports.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-12 text-center">
        <p className="text-gray-500 text-sm">No reports found matching your filters.</p>
        <p className="text-gray-400 text-xs mt-1">The pipeline may still be running its first fetch.</p>
      </div>
    )
  }

  return (
    <div>
      <div className="text-xs text-gray-400 mb-3">{total.toLocaleString()} reports</div>
      <div className="space-y-3">
        {reports.map((report) => (
          <ReportCard key={report.cve_id} report={report} />
        ))}
      </div>

      {pages > 1 && (
        <div className="flex items-center justify-center gap-3 mt-6">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="p-2 border border-gray-200 rounded hover:bg-gray-50 disabled:opacity-40 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <span className="text-sm text-gray-600">
            Page {page} of {pages}
          </span>
          <button
            onClick={() => setPage((p) => Math.min(pages, p + 1))}
            disabled={page === pages}
            className="p-2 border border-gray-200 rounded hover:bg-gray-50 disabled:opacity-40 transition-colors"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  )
}
