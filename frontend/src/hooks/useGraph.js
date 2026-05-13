import { useQuery } from '@tanstack/react-query'
import { fetchGraph, fetchEgoGraph } from '../api/graph.js'

export function useGraph(tags) {
  const tagStr = Array.isArray(tags) ? tags.join(',') : tags
  return useQuery({
    queryKey: ['graph', tagStr],
    queryFn: () => fetchGraph(tagStr),
    enabled: !!tagStr,
  })
}

export function useEgoGraph(cveId) {
  return useQuery({
    queryKey: ['ego-graph', cveId],
    queryFn: () => fetchEgoGraph(cveId),
    enabled: !!cveId,
  })
}
