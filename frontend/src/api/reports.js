import client from './client.js'

export const fetchReports = (params) =>
  client.get('/api/reports', { params }).then((r) => r.data)

export const fetchReport = (cveId) =>
  client.get(`/api/reports/${cveId}`).then((r) => r.data)
