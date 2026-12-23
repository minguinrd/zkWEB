import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Reports } from './Reports'

const day = {
  user_id: '2',
  name: 'Luis Peña',
  date: '2026-01-05',
  first: '7:58 AM',
  last: '4:03 PM',
  hours: '8:05',
  times: '7:58 AM, 12:01 PM, 4:03 PM',
}

test('shows each day and offers every export with the same filters', async () => {
  const calls = mockApi({
    'GET /api/people': [],
    'GET /api/daily': { items: [day, { ...day, user_id: '3', last: null, hours: null }], total: 2 },
  })
  renderPage(<Reports />, '/reports?from=2026-01-05&to=2026-01-31')
  expect(await screen.findByRole('cell', { name: '8:05' })).toBeVisible()
  expect(screen.queryByRole('columnheader', { name: 'ID' })).toBeNull()
  // Phones show each row as a card, so every value carries its heading.
  expect(screen.getByRole('cell', { name: '8:05' })).toHaveAttribute('data-label', 'Hours between')
  expect(screen.getAllByRole('cell', { name: '—' })).toHaveLength(2)
  expect(calls.some((c) => c.path === '/api/daily?from=2026-01-05&to=2026-01-31')).toBe(true)
  for (const [name, ext] of [
    ['Export CSV', 'csv'],
    ['Export Excel', 'xlsx'],
    ['Print or PDF', 'html'],
  ]) {
    expect(screen.getByRole('link', { name })).toHaveAttribute(
      'href',
      `/api/daily.${ext}?from=2026-01-05&to=2026-01-31`,
    )
  }
})
