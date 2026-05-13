import { useQuery } from '@tanstack/react-query'
import { fetchReports, fetchReport } from '../api/reports.js'

export function useReports(params) {
  return useQuery({
    queryKey: ['reports', params],
    queryFn: () => fetchReports(params),
    keepPreviousData: true,
  })
}

export function useReport(cveId) {
  return useQuery({
    queryKey: ['report', cveId],
    queryFn: () => fetchReport(cveId),
    enabled: !!cveId,
  })
}
