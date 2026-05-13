import { useQuery } from '@tanstack/react-query'
import { fetchPipelineStatus } from '../api/pipeline.js'

export function usePipeline() {
  return useQuery({
    queryKey: ['pipeline-status'],
    queryFn: fetchPipelineStatus,
    refetchInterval: 60000,
  })
}
