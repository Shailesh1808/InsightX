import client from './client.js'

export const fetchTags = () =>
  client.get('/api/tags').then((r) => r.data)

export const fetchTagPreferences = () =>
  client.get('/api/tags/preferences').then((r) => r.data)

export const saveTagPreferences = (tags) =>
  client.put('/api/tags/preferences', { tags }).then((r) => r.data)
