import { ArrowLeft } from 'lucide-react'
import ReportCard from '../feed/ReportCard.jsx'

export default function SearchResults({ result, query, onBack }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <button
          onClick={onBack}
          className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-900 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Feed
        </button>
        <span className="text-gray-300">|</span>
        <span className="text-sm text-gray-400">Results for "{query}"</span>
      </div>

      <div className="bg-gray-50 border-l-4 border-gray-900 rounded-r-lg p-4">
        <p className="text-sm font-medium text-gray-500 mb-2">AI Analysis</p>
        <p className="text-sm text-gray-800 leading-relaxed whitespace-pre-wrap">{result.answer}</p>
      </div>

      {result.sources?.length > 0 && (
        <div>
          <p className="text-xs text-gray-400 font-medium uppercase tracking-wide mb-2">
            Sources used ({result.sources.length})
          </p>
          <div className="space-y-3">
            {result.sources.map((report) => (
              <ReportCard key={report.cve_id} report={report} />
            ))}
          </div>
        </div>
      )}

      {result.sources?.length === 0 && (
        <p className="text-sm text-gray-400 italic">No specific reports cited.</p>
      )}
    </div>
  )
}
