import { useState, useEffect, useRef } from 'react'
import { Search, Loader2 } from 'lucide-react'
import { useSearch } from '../../hooks/useSearch.js'
import SearchResults from './SearchResults.jsx'
import ReportFeed from '../feed/ReportFeed.jsx'

const PLACEHOLDERS = [
  'Ask about recent ransomware attacks...',
  'Which critical vulnerabilities affect Windows?',
  'Explain the latest zero-day exploits...',
  'What cloud security threats emerged this week?',
]

const EXAMPLE_CHIPS = [
  'Latest critical vulnerabilities',
  'Ransomware attacks this month',
  'Zero-days affecting Microsoft',
  'AI and machine learning threats',
  'Critical infrastructure attacks',
  'Supply chain compromises',
]

export default function ThreatSearch({ feedFilters }) {
  const [query, setQuery] = useState('')
  const [submittedQuery, setSubmittedQuery] = useState('')
  const [placeholderIdx, setPlaceholderIdx] = useState(0)
  const { result, loading, error, search, clear } = useSearch()
  const inputRef = useRef(null)

  useEffect(() => {
    const interval = setInterval(() => {
      setPlaceholderIdx((i) => (i + 1) % PLACEHOLDERS.length)
    }, 3000)
    return () => clearInterval(interval)
  }, [])

  const handleSubmit = (q) => {
    const trimmed = q.trim()
    if (!trimmed) return
    setSubmittedQuery(trimmed)
    search(trimmed)
  }

  const handleBack = () => {
    setQuery('')
    setSubmittedQuery('')
    clear()
  }

  return (
    <div>
      {!result && (
        <div className="mb-6">
          <form
            onSubmit={(e) => { e.preventDefault(); handleSubmit(query) }}
            className="flex gap-2"
          >
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={PLACEHOLDERS[placeholderIdx]}
                className="w-full pl-9 pr-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-1 focus:ring-gray-900 focus:border-gray-900 transition-colors"
              />
            </div>
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="px-4 py-2.5 bg-gray-900 text-white text-sm rounded-lg font-medium hover:bg-gray-800 disabled:opacity-50 transition-colors"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Search'}
            </button>
          </form>

          <div className="flex flex-wrap gap-2 mt-3">
            {EXAMPLE_CHIPS.map((chip) => (
              <button
                key={chip}
                onClick={() => { setQuery(chip); handleSubmit(chip) }}
                disabled={loading}
                className="px-3 py-1 text-xs border border-gray-200 rounded-full text-gray-600 hover:border-gray-400 hover:text-gray-900 transition-colors disabled:opacity-40"
              >
                {chip}
              </button>
            ))}
          </div>
        </div>
      )}

      {error && !result && (
        <div className="bg-red-50 border border-red-200 text-red-600 text-sm rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {result && (
        <SearchResults result={result} query={submittedQuery} onBack={handleBack} />
      )}

      {!result && (
        <ReportFeed filters={feedFilters} />
      )}
    </div>
  )
}
