import { render } from '@testing-library/react'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { vi } from 'vitest'
import { Providers } from '@/Providers'

export type Call = { method: string; path: string; body: unknown }

/**
 * Answers fetch from a table such as {'GET /api/status': {...}} and records every call.
 * The person is an administrator unless the table says otherwise.
 */
export function mockApi(table: Record<string, unknown>) {
  const routes: Record<string, unknown> = {
    'GET /api/me': { username: 'admin', role: 'admin' },
    ...table,
  }
  const calls: Call[] = []
  vi.stubGlobal('fetch', async (path: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    calls.push({ method, path, body: init.body ? JSON.parse(String(init.body)) : undefined })
    const key = `${method} ${path.split('?')[0]}`
    if (!(key in routes)) return Response.json({ detail: `unmocked ${key}` }, { status: 500 })
    const reply = routes[key]
    if (reply instanceof Response) return reply.clone()
    return reply === null ? new Response(null, { status: 204 }) : Response.json(reply)
  })
  return calls
}

export function renderPage(page: ReactNode, url = '/') {
  return render(
    <Providers>
      <MemoryRouter initialEntries={[url]}>{page}</MemoryRouter>
    </Providers>,
  )
}
