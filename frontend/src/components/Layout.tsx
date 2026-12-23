import { useMutation } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet } from 'react-router'
import { LanguageSwitch } from '@/components/LanguageSwitch'
import { LoadError } from '@/components/LoadError'
import { PasswordDialog } from '@/components/PasswordDialog'
import { Button, buttonVariants } from '@/components/ui/button'
import { type Role, send } from '@/lib/api'
import { useCan, useMe } from '@/lib/useMe'
import { t } from '@/lib/i18n'

const LINKS: { to: string; label: string; role: Role }[] = [
  { to: '/', label: t('Dashboard'), role: 'viewer' },
  { to: '/users', label: t('Users'), role: 'operator' },
  { to: '/attendance', label: t('Attendance'), role: 'viewer' },
  { to: '/reports', label: t('Reports'), role: 'viewer' },
  { to: '/device', label: t('Device'), role: 'admin' },
  { to: '/accounts', label: t('Accounts'), role: 'admin' },
  { to: '/activity', label: t('Activity'), role: 'admin' },
]

/** Wraps routes that need at least this role. */
export function Require({ role }: { role: Role }) {
  return useCan(role) ? <Outlet /> : <Navigate to="/" replace />
}

function NavItem({ to, label, role }: (typeof LINKS)[number]) {
  if (!useCan(role)) return null
  return (
    <NavLink
      to={to}
      end
      className={({ isActive }) => buttonVariants({ variant: isActive ? 'secondary' : 'ghost' })}
    >
      {label}
    </NavLink>
  )
}

export function Layout() {
  const me = useMe()
  const logout = useMutation({
    mutationFn: () => send('POST', '/api/logout'),
    // A full page load also drops every cached answer.
    onSuccess: () => window.location.assign('/login'),
  })

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 p-4">
      <header className="flex flex-wrap items-center gap-2 border-b pb-4">
        <span className="mr-4 font-semibold">zkWEB</span>
        <nav aria-label={t('Main')} className="flex flex-1 flex-wrap gap-1">
          {LINKS.map((link) => (
            <NavItem key={link.to} {...link} />
          ))}
        </nav>
        <LanguageSwitch />
        {me.data && <PasswordDialog username={me.data.username} />}
        <Button variant="outline" disabled={logout.isPending} onClick={() => logout.mutate()}>
          {t('Log out')}
        </Button>
      </header>
      <main className="flex flex-col gap-4">
        {me.data && <Outlet />}
        {me.error && <LoadError error={me.error} onRetry={() => me.refetch()} />}
      </main>
    </div>
  )
}
