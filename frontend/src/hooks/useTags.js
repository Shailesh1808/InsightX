import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { fetchTags, fetchTagPreferences, saveTagPreferences } from '../api/tags.js'

export function useTags() {
  return useQuery({
    queryKey: ['tags'],
    queryFn: fetchTags,
  })
}

export function useTagPreferences() {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: ['tag-preferences'],
    queryFn: fetchTagPreferences,
  })

  const mutation = useMutation({
    mutationFn: saveTagPreferences,
    onSuccess: (data) => {
      queryClient.setQueryData(['tag-preferences'], data)
    },
  })

  return {
    preferences: query.data?.preferred_tags || [],
    isLoading: query.isLoading,
    savePreferences: mutation.mutate,
  }
}
