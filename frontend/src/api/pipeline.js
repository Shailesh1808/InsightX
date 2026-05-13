import client from './client.js'

export const fetchPipelineStatus = () =>
  client.get('/api/pipeline/status').then((r) => r.data)

export const triggerPipeline = () =>
  client.post('/api/pipeline/run').then((r) => r.data)
