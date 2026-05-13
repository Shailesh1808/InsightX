import { useState } from 'react'
import { searchThreats } from '../api/search.js'

export function useSearch() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const search = async (query) => {
    if (!query.trim()) return
    setLoading(true)
    setError(null)
    try {
      const data = await searchThreats(query)
      setResult(data)
    } catch (err) {
      setError('Search unavailable, please try again.')
    } finally {
      setLoading(false)
    }
  }

  const clear = () => {
    setResult(null)
    setError(null)
  }

  return { result, loading, error, search, clear }
}
