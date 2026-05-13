import { useState, useEffect } from 'react'
import { ArrowLeft } from 'lucide-react'
import Sidebar from '../components/layout/Sidebar.jsx'
import GraphView from '../components/graph/GraphView.jsx'
import { useGraph } from '../hooks/useGraph.js'
import { useTagPreferences } from '../hooks/useTags.js'
import TagChip from '../components/tags/TagChip.jsx'

export default function GraphPage() {
  const { preferences, isLoading: prefsLoading } = useTagPreferences()
  const [selectedTags, setSelectedTags] = useState([])

  useEffect(() => {
    if (!prefsLoading && preferences.length > 0) {
      setSelectedTags(preferences)
    }
  }, [prefsLoading, preferences.join(',')])

  const tagStr = selectedTags.join(',')
  const { data: graphData, isLoading } = useGraph(selectedTags.length > 0 ? selectedTags : null)

  const handleTagToggle = (next) => {
    setSelectedTags(next)
  }

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar selectedTags={selectedTags} onTagToggle={handleTagToggle} />
      <div className="flex-1 flex flex-col" style={{ marginLeft: 260 }}>
        {selectedTags.length === 0 ? (
          <div className="flex-1 flex flex-col items-center justify-center text-center">
            <div className="text-gray-300 text-6xl mb-4">←</div>
            <p className="text-gray-600 font-medium">Select topics in the sidebar to explore the threat graph</p>
            <p className="text-gray-400 text-sm mt-1">Use the Topics panel on the left to filter</p>
          </div>
        ) : (
          <div className="flex-1 relative">
            <div className="absolute top-4 left-4 z-10 bg-white border border-gray-200 rounded-lg px-4 py-2 shadow-sm flex items-center gap-3">
              <span className="text-sm font-semibold text-gray-900">Threat Graph</span>
              <div className="flex flex-wrap gap-1">
                {selectedTags.map((t) => <TagChip key={t} name={t} selected />)}
              </div>
              {graphData && (
                <span className="text-xs text-gray-400">{graphData.nodes?.length || 0} reports</span>
              )}
            </div>

            {isLoading ? (
              <div className="flex items-center justify-center h-full text-gray-400 text-sm">
                Loading graph data...
              </div>
            ) : (
              <GraphView graphData={graphData} selectedTags={selectedTags} />
            )}
          </div>
        )}
      </div>
    </div>
  )
}
