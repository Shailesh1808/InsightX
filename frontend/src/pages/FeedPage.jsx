import { useState, useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import Sidebar from '../components/layout/Sidebar.jsx'
import MainContent from '../components/layout/MainContent.jsx'
import ThreatSearch from '../components/search/ThreatSearch.jsx'
import { useTagPreferences } from '../hooks/useTags.js'

export default function FeedPage() {
  const { preferences, isLoading: prefsLoading } = useTagPreferences()
  const [selectedTags, setSelectedTags] = useState([])
  const [severity, setSeverity] = useState('')
  const [source, setSource] = useState('')
  const [searchParams] = useSearchParams()

  useEffect(() => {
    if (!prefsLoading && preferences.length > 0) {
      setSelectedTags(preferences)
    }
  }, [prefsLoading, preferences.join(',')])

  const feedFilters = {
    ...(selectedTags.length > 0 ? { tags: selectedTags.join(',') } : {}),
    ...(severity ? { severity } : {}),
    ...(source ? { source } : {}),
  }

  return (
    <div className="flex">
      <Sidebar selectedTags={selectedTags} onTagToggle={setSelectedTags} />
      <MainContent>
        <div className="flex items-start justify-between mb-4">
          <h1 className="text-xl font-bold text-gray-900">Threat Intelligence Feed</h1>
          <div className="flex gap-2">
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="border border-gray-200 rounded px-2 py-1.5 text-sm text-gray-600 focus:outline-none focus:ring-1 focus:ring-gray-900 bg-white"
            >
              <option value="">All severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="HIGH">High</option>
              <option value="MEDIUM">Medium</option>
              <option value="LOW">Low</option>
            </select>
            <select
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="border border-gray-200 rounded px-2 py-1.5 text-sm text-gray-600 focus:outline-none focus:ring-1 focus:ring-gray-900 bg-white"
            >
              <option value="">All sources</option>
              <option value="NVD">NVD</option>
              <option value="CISA KEV">CISA KEV</option>
              <option value="MSRC">MSRC</option>
              <option value="Red Hat">Red Hat</option>
              <option value="Ubuntu">Ubuntu</option>
            </select>
          </div>
        </div>

        <ThreatSearch feedFilters={feedFilters} />
      </MainContent>
    </div>
  )
}
