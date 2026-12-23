import { useQuery } from '@tanstack/react-query'
import { api, type Me } from '@/lib/api'

/** The account that is logged in. */
export function useMe() {
  return useQuery({ queryKey: ['me'], queryFn: () => api<Me>('/api/me'), staleTime: 60_000 })
}
