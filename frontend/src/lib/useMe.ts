import { useQuery } from '@tanstack/react-query'
import { api, type Me, type Role, ROLES } from '@/lib/api'

/** The account that is logged in. */
export function useMe() {
  return useQuery({ queryKey: ['me'], queryFn: () => api<Me>('/api/me'), staleTime: 60_000 })
}

const RANK = Object.keys(ROLES)

/** Whether the logged-in account has at least this role. The server enforces it too. */
export function useCan(role: Role) {
  const { data } = useMe()
  return !!data && RANK.indexOf(data.role) >= RANK.indexOf(role)
}
