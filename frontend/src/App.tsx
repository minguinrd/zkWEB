import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { AdminOnly, Layout } from '@/components/Layout'
import { Accounts } from '@/pages/Accounts'
import { Attendance } from '@/pages/Attendance'
import { Dashboard } from '@/pages/Dashboard'
import { Device } from '@/pages/Device'
import { Login } from '@/pages/Login'
import { Reports } from '@/pages/Reports'
import { Users } from '@/pages/Users'
import { Providers } from '@/Providers'

export default function App() {
  return (
    <Providers>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="attendance" element={<Attendance />} />
            <Route path="reports" element={<Reports />} />
            <Route element={<AdminOnly />}>
              <Route path="users" element={<Users />} />
              <Route path="device" element={<Device />} />
              <Route path="accounts" element={<Accounts />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </Providers>
  )
}
