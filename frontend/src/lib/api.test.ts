import { expect, test } from 'vitest'
import { showTime } from './api'

test.each([
  ['00:05:09', '12:05:09 AM'],
  ['11:59:00', '11:59:00 AM'],
  ['12:00:00', '12:00:00 PM'],
  ['13:20:05', '1:20:05 PM'],
  ['13:20:05.999993', '1:20:05 PM'],
])('shows %s as %s', (stored, shown) => {
  expect(showTime(`2026-01-05T${stored}`)).toBe(`2026-01-05 ${shown}`)
})
