import { X, ExternalLink } from 'lucide-react'
import { useReport } from '../../hooks/useReports.js'
import CVSSScore from '../common/CVSSScore.jsx'
import SeverityBadge from '../common/SeverityBadge.jsx'
import TagChip from '../tags/TagChip.jsx'

function SummarySection({ title, content }) {
  if (!content) return null
  return (
    <div className="space-y-1">
      <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide">{title}</h4>
      <p className="text-sm text-gray-800 leading-relaxed">{content}</p>
    </div>
  )
}

export default function ReportExpanded({ cveId, onClose }) {
  const { data: report, isLoading, error } = useReport(cveId)

  if (isLoading) {
    return (
      <div className="border-t border-gray-100 bg-gray-50 p-6">
        <div className="space-y-3">
          <div className="skeleton h-3 w-full rounded" />
          <div className="skeleton h-3 w-4/5 rounded" />
          <div className="skeleton h-3 w-3/4 rounded" />
        </div>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="border-t border-gray-100 bg-gray-50 p-6 text-sm text-gray-500">
        Failed to load report details.
      </div>
    )
  }

  const summary = report.summary

  return (
    <div className="border-t border-gray-100 bg-gray-50 p-6">
      <div className="flex justify-between items-start mb-4">
        <div className="flex items-center gap-3">
          <CVSSScore score={report.cvss_score} severity={report.severity} size="lg" />
          <SeverityBadge severity={report.severity} />
          <span className="text-xs text-gray-400 font-mono">{report.cvss_version && `CVSS ${report.cvss_version}`}</span>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-gray-200 rounded transition-colors">
          <X className="w-4 h-4 text-gray-500" />
        </button>
      </div>

      {summary ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-5">
          <SummarySection title="What Happened" content={summary.what_happened} />
          <SummarySection title="Who Is Affected" content={summary.who_is_affected} />
          <SummarySection title="How The Attack Works" content={summary.how_attack_works} />
          <SummarySection title="Why It Matters" content={summary.why_it_matters} />
        </div>
      ) : (
        <div className="mb-5">
          <p className="text-sm text-gray-600 leading-relaxed">{report.description}</p>
          <p className="text-xs text-gray-400 mt-2 italic">AI summary not yet generated for this report.</p>
        </div>
      )}

      {report.tags?.length > 0 && (
        <div className="flex flex-wrap gap-1 mb-4">
          {report.tags.map((tag) => (
            <TagChip key={tag} name={tag} />
          ))}
        </div>
      )}

      {report.references?.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Resources & References</h4>
          <ul className="space-y-1">
            {report.references.slice(0, 8).map((url, i) => {
              let domain = url
              try { domain = new URL(url).hostname } catch {}
              return (
                <li key={i}>
                  <a
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-xs text-blue-600 hover:underline"
                  >
                    <ExternalLink className="w-3 h-3" />
                    {domain}
                  </a>
                </li>
              )
            })}
          </ul>
        </div>
      )}
    </div>
  )
}
