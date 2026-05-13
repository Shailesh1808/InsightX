import client from './client.js'

export const searchThreats = (query) =>
  client.post('/api/search', { query }).then((r) => r.data)
