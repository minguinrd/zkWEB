import { t } from '@/lib/i18n'

/** From least to most access. */
export const ROLES = {
  viewer: t('Viewer'),
  operator: t('Operator'),
  admin: t('Administrator'),
}
export type Role = keyof typeof ROLES

export type Me = { username: string; role: Role }
export type Account = Me & { id: number }

export type ActivityEntry = { at: string; username: string; action: string; detail: string }

/** Same as in the backend's accounts.py. */
export const MIN_PASSWORD = 12

export type Status = {
  online: boolean
  device: {
    name: string
    serial: string
    firmware: string
    time: string | null
    users: number
    punches: number
    punch_capacity: number
    fingers: number
  } | null
  busy: boolean
  error: string | null
  last_backup: string | null
  backup_overdue: boolean
  stored_punches: number
  last_success: string | null
  last_error: string | null
}

export type Backup = { date: string; size: number }

export type DeviceUser = {
  user_id: string
  name: string
  card: number
  is_admin: boolean
  has_pin: boolean
  other_role: boolean
  fingers: number[]
}

export type Person = { user_id: string; name: string }

export type Punch = Person & { timestamp: string; state: string | null }

/** One person's day. last and hours are null when there was only an arrival. */
export type DailyRow = Person & {
  date: string
  first: string
  last: string | null
  hours: string | null
  times: string
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** FastAPI sends a string, or a list of {msg} for invalid fields. */
async function errorMessage(response: Response): Promise<string> {
  const body = await response.json().catch(() => null)
  if (typeof body?.detail === 'string') return body.detail
  if (Array.isArray(body?.detail)) return body.detail.map((d: { msg: string }) => d.msg).join('. ')
  return t('The server answered with error {status}.', { status: response.status })
}

export async function api<T = void>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new ApiError(0, t('Cannot reach the zkWEB server.'))
  }
  if (response.status === 401 && path !== '/api/login') window.location.assign('/login')
  if (!response.ok) throw new ApiError(response.status, await errorMessage(response))
  const text = await response.text()
  return (text ? JSON.parse(text) : undefined) as T
}

export function send<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  return api<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

/** Device times are local to the K20. Show them as stored; never convert time zones. */
export function showTime(iso: string | null) {
  if (!iso) return t('Never')
  const [date, time] = iso.split('T')
  const hour = Number(time.slice(0, 2))
  return `${date} ${hour % 12 || 12}${time.slice(2, 8)} ${hour < 12 ? 'AM' : 'PM'}`
}
