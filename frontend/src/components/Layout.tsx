import { useMutation } from '@tanstack/react-query'
import { Navigate, NavLink, Outlet } from 'react-router'
import { LoadError } from '@/components/LoadError'
import { PasswordDialog } from '@/components/PasswordDialog'
import { Button, buttonVariants } from '@/components/ui/button'
import { send } from '@/lib/api'
import { useMe } from '@/lib/useMe'

const LINKS = [
  { to: '/', label: 'Dashboard' },
  { to: '/users', label: 'Users', admin: true },
  { to: '/attendance', label: 'Attendance' },
  { to: '/reports', label: 'Reports' },
  { to: '/device', label: 'Device', admin: true },
  { to: '/accounts', label: 'Accounts', admin: true },
]

/** Wraps routes for administrators. The server enforces this too. */
export function AdminOnly() {
  return useMe().data?.role === 'admin' ? <Outlet /> : <Navigate to="/" replace />
}

export function Layout() {
  const me = useMe()
  const links = LINKS.filter((link) => !link.admin || me.data?.role === 'admin')
  const logout = useMutation({
    mutationFn: () => send('POST', '/api/logout'),
    // A full page load also drops every cached answer.
    onSuccess: () => window.location.assign('/login'),
  })

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 p-4">
      <header className="flex flex-wrap items-center gap-2 border-b pb-4">
        <span className="mr-4 font-semibold">zkWEB</span>
        <nav aria-label="Main" className="flex flex-1 flex-wrap gap-1">
          {links.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              end
              className={({ isActive }) =>
                buttonVariants({ variant: isActive ? 'secondary' : 'ghost' })
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        {me.data && <PasswordDialog username={me.data.username} />}
        <Button variant="outline" disabled={logout.isPending} onClick={() => logout.mutate()}>
          Log out
        </Button>
      </header>
      <main className="flex flex-col gap-4">
        {me.data && <Outlet />}
        {me.error && <LoadError error={me.error} onRetry={() => me.refetch()} />}
      </main>
    </div>
  )
}
