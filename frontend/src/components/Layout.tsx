import { useMutation, useQuery } from '@tanstack/react-query'
import { NavLink, Outlet } from 'react-router'
import { LoadError } from '@/components/LoadError'
import { Button, buttonVariants } from '@/components/ui/button'
import { api, send } from '@/lib/api'

const LINKS = [
  { to: '/', label: 'Dashboard' },
  { to: '/users', label: 'Users' },
  { to: '/attendance', label: 'Attendance' },
  { to: '/reports', label: 'Reports' },
  { to: '/device', label: 'Device' },
]

export function Layout() {
  const me = useQuery({ queryKey: ['me'], queryFn: () => api('/api/me').then(() => true) })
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
          {LINKS.map(({ to, label }) => (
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
