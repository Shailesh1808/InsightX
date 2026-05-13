import client from './client.js'

export const fetchGraph = (tags) =>
  client.get('/api/graph', { params: { tags } }).then((r) => r.data)

export const fetchEgoGraph = (cveId) =>
  client.get(`/api/graph/${cveId}`).then((r) => r.data)
