import { useRef, useState, useCallback, useEffect } from 'react'
import { X } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { severityColor } from '../../utils/severity.js'
import { useReport } from '../../hooks/useReports.js'
import ReportExpanded from '../feed/ReportExpanded.jsx'

let ForceGraph2D = null

export default function GraphView({ graphData, selectedTags }) {
  const [ForceGraphComponent, setForceGraphComponent] = useState(null)
  const [selectedNode, setSelectedNode] = useState(null)
  const graphRef = useRef()

  useEffect(() => {
    import('react-force-graph-2d').then((mod) => {
      setForceGraphComponent(() => mod.default)
    })
  }, [])

  const navigate = useNavigate()

  const nodes = (graphData?.nodes || []).map((n) => ({
    ...n,
    val: Math.max(2, (n.cvss_score || 5) * 0.8),
    color: n.cluster_color || severityColor(n.severity),
  }))

  const links = (graphData?.edges || []).map((e) => ({
    source: e.source,
    target: e.target,
    score: e.score,
  }))

  const handleNodeClick = useCallback((node) => {
    setSelectedNode(node)
  }, [])

  if (!ForceGraphComponent) {
    return (
      <div className="flex items-center justify-center h-full text-gray-400 text-sm">
        Loading graph...
      </div>
    )
  }

  if (nodes.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center">
        <p className="text-gray-400 text-sm">No data for selected topics.</p>
        <p className="text-gray-300 text-xs mt-1">The pipeline may still be processing.</p>
      </div>
    )
  }

  return (
    <div className="relative w-full h-full">
      <ForceGraphComponent
        ref={graphRef}
        graphData={{ nodes, links }}
        nodeId="id"
        nodeVal="val"
        nodeColor="color"
        nodeLabel="cve_id"
        linkColor={() => 'rgba(148,163,184,0.3)'}
        linkWidth={0.5}
        onNodeClick={handleNodeClick}
        d3VelocityDecay={0.3}
        d3AlphaDecay={0.02}
        chargeStrength={-120}
        linkDistance={60}
        cooldownTicks={100}
        width={window.innerWidth - 260}
        height={window.innerHeight}
      />

      {selectedNode && (
        <div
          className="absolute top-0 right-0 h-full bg-white border-l border-gray-200 overflow-y-auto"
          style={{ width: 380 }}
        >
          <div className="p-4 border-b border-gray-100 flex items-start justify-between">
            <div>
              <p className="font-mono text-xs text-gray-400">{selectedNode.cve_id}</p>
              <p className="font-semibold text-sm text-gray-900 mt-0.5 leading-snug">{selectedNode.title}</p>
            </div>
            <button
              onClick={() => setSelectedNode(null)}
              className="p-1 hover:bg-gray-100 rounded ml-2 flex-shrink-0"
            >
              <X className="w-4 h-4 text-gray-400" />
            </button>
          </div>
          <ReportExpanded cveId={selectedNode.cve_id} onClose={() => setSelectedNode(null)} />
          <div className="p-4 border-t border-gray-100">
            <button
              onClick={() => navigate(`/feed?report=${selectedNode.cve_id}`)}
              className="text-xs text-blue-600 hover:underline"
            >
              View in Feed →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
