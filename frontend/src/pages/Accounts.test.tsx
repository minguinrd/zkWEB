import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Accounts } from './Accounts'

const vera = { id: 2, username: 'vera', role: 'viewer' }

test('adds an account as viewer by default', async () => {
  const calls = mockApi({ 'GET /api/accounts': [vera], 'POST /api/accounts': null })
  renderPage(<Accounts />)
  await userEvent.click(await screen.findByRole('button', { name: 'Add account' }))
  const dialog = await screen.findByRole('dialog')
  await userEvent.type(within(dialog).getByLabelText('Username'), 'luis')
  await userEvent.type(within(dialog).getByLabelText('Password'), 'a long password')
  await userEvent.click(within(dialog).getByRole('button', { name: 'Save' }))
  await waitFor(() =>
    expect(calls.find((c) => c.method === 'POST')?.body).toEqual({
      username: 'luis',
      password: 'a long password',
      role: 'viewer',
    }),
  )
})

test('editing without a password keeps it', async () => {
  const calls = mockApi({ 'GET /api/accounts': [vera], 'PUT /api/accounts/2': null })
  renderPage(<Accounts />)
  await userEvent.click(await screen.findByRole('button', { name: 'Edit vera' }))
  const dialog = await screen.findByRole('dialog')
  await userEvent.click(within(dialog).getByRole('combobox', { name: 'Role' }))
  await userEvent.click(await screen.findByRole('option', { name: 'Operator' }))
  await userEvent.click(within(dialog).getByRole('button', { name: 'Save' }))
  await waitFor(() =>
    expect(calls.find((c) => c.method === 'PUT')?.body).toEqual({ role: 'operator', password: null }),
  )
})

test('refusing to delete the last administrator is explained', async () => {
  mockApi({
    'GET /api/accounts': [vera],
    'DELETE /api/accounts/2': Response.json({ detail: 'only administrator' }, { status: 409 }),
  })
  renderPage(<Accounts />)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete vera' }))
  const dialog = await screen.findByRole('alertdialog')
  await userEvent.click(within(dialog).getByRole('button', { name: 'Delete' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent('only administrator')
})
