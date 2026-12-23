import { useSearchParams } from 'react-router'

/** Person, dates and page of a punch list, kept in the URL. */
export function useFilters() {
  const [params, setParams] = useSearchParams()
  const page = Math.max(1, Number(params.get('page')) || 1)
  const filters = new URLSearchParams()
  for (const key of ['user_id', 'from', 'to']) {
    const value = params.get(key)
    if (value) filters.set(key, value)
  }
  const query = new URLSearchParams(filters)
  if (page > 1) query.set('page', String(page))

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(filters)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  function goTo(target: number) {
    const next = new URLSearchParams(filters)
    if (target > 1) next.set('page', String(target))
    setParams(next)
  }

  return { page, filters, query, setFilter, goTo, clear: () => setParams({}) }
}

export type Filters = ReturnType<typeof useFilters>
