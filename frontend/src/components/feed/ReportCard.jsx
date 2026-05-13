import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { severityColor } from '../../utils/severity.js'
import CVSSScore from '../common/CVSSScore.jsx'
import SeverityBadge from '../common/SeverityBadge.jsx'
import TagChip from '../tags/TagChip.jsx'
import ReportExpanded from './ReportExpanded.jsx'
import { shortDate } from '../../utils/dates.js'

export default function ReportCard({ report }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const expandedCve = searchParams.get('report')
  const isExpanded = expandedCve === report.cve_id

  const toggle = () => {
    if (isExpanded) {
      searchParams.delete('report')
    } else {
      searchParams.set('report', report.cve_id)
    }
    setSearchParams(searchParams)
  }

  const borderColor = severityColor(report.severity)

  return (
    <div className="bg-white border border-gray-200 rounded-lg overflow-hidden shadow-sm hover:border-gray-300 transition-colors">
      <div
        className="flex gap-0 cursor-pointer"
        onClick={toggle}
      >
        <div
          className="w-1 flex-shrink-0"
          style={{ backgroundColor: borderColor }}
        />
        <div className="flex flex-1 justify-between items-start p-4 gap-4">
          <div className="flex-1 min-w-0">
            <p className="font-mono text-xs text-gray-400 mb-0.5">{report.cve_id}</p>
            <h3 className="font-semibold text-gray-900 text-sm leading-snug truncate">{report.title}</h3>
            {report.affected_systems?.length > 0 && (
              <p className="text-xs text-gray-500 mt-0.5 truncate">
                {report.affected_systems.slice(0, 3).join(' · ')}
              </p>
            )}
            <div className="flex flex-wrap gap-1 mt-2">
              {report.tags?.slice(0, 3).map((tag) => (
                <TagChip key={tag} name={tag} />
              ))}
            </div>
          </div>
          <div className="flex flex-col items-end gap-1 flex-shrink-0 text-right">
            <CVSSScore score={report.cvss_score} severity={report.severity} size="lg" />
            <SeverityBadge severity={report.severity} />
            <p className="text-xs text-gray-400">{shortDate(report.published_at)}</p>
            <p className="text-xs text-gray-400">{report.source_name}</p>
          </div>
        </div>
      </div>

      {isExpanded && (
        <ReportExpanded
          cveId={report.cve_id}
          onClose={toggle}
        />
      )}
    </div>
  )
}
