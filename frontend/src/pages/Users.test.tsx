import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Users } from './Users'

const luis = {
  user_id: '2',
  name: 'Luis Peña',
  card: 1234567,
  is_admin: false,
  has_pin: true,
  fingers: [6],
}

test('saving with the PIN untouched keeps the current PIN', async () => {
  const calls = mockApi({ 'GET /api/users': [luis], 'PUT /api/users/2': null })
  renderPage(<Users />)
  await userEvent.click(await screen.findByRole('button', { name: 'Edit Luis Peña' }))
  const dialog = await screen.findByRole('dialog')
  expect(within(dialog).getByLabelText('ID')).toHaveAttribute('readonly')
  await userEvent.click(within(dialog).getByRole('button', { name: 'Save' }))
  await waitFor(() => expect(calls.find((c) => c.method === 'PUT')).toBeDefined())
  expect(calls.find((c) => c.method === 'PUT')?.body).toEqual({
    name: 'Luis Peña',
    card: 1234567,
    pin: null,
    is_admin: false,
  })
})

test('remove PIN sends an empty PIN', async () => {
  const calls = mockApi({ 'GET /api/users': [luis], 'PUT /api/users/2': null })
  renderPage(<Users />)
  await userEvent.click(await screen.findByRole('button', { name: 'Edit Luis Peña' }))
  const dialog = await screen.findByRole('dialog')
  await userEvent.click(within(dialog).getByRole('checkbox', { name: 'Remove PIN' }))
  await userEvent.click(within(dialog).getByRole('button', { name: 'Save' }))
  await waitFor(() =>
    expect(calls.find((c) => c.method === 'PUT')?.body).toMatchObject({ pin: '' }),
  )
})

test('adding a taken ID shows the reason in the form', async () => {
  mockApi({
    'GET /api/users': [luis],
    'POST /api/users': Response.json({ detail: 'ID 2 is already in use' }, { status: 409 }),
  })
  renderPage(<Users />)
  await userEvent.click(await screen.findByRole('button', { name: 'Add user' }))
  const dialog = await screen.findByRole('dialog')
  await userEvent.type(within(dialog).getByLabelText('ID'), '2')
  await userEvent.type(within(dialog).getByLabelText('Name'), 'Eva')
  await userEvent.click(within(dialog).getByRole('button', { name: 'Save' }))
  expect(await within(dialog).findByRole('alert')).toHaveTextContent('ID 2 is already in use')
})

test('delete explains what is lost and then deletes', async () => {
  const calls = mockApi({ 'GET /api/users': [luis], 'DELETE /api/users/2': null })
  renderPage(<Users />)
  await userEvent.click(await screen.findByRole('button', { name: 'Delete Luis Peña' }))
  const dialog = await screen.findByRole('alertdialog')
  expect(dialog).toHaveTextContent(/fingerprints/)
  expect(dialog).toHaveTextContent(/history is kept/)
  await userEvent.click(within(dialog).getByRole('button', { name: 'Delete' }))
  await waitFor(() => expect(calls.some((c) => c.method === 'DELETE')).toBe(true))
})

test('shows which fingerprints are enrolled', async () => {
  mockApi({ 'GET /api/users': [{ ...luis, fingers: [0, 6] }, { ...luis, user_id: '3', fingers: [] }] })
  renderPage(<Users />)
  expect(await screen.findByText('No. 0, 6')).toBeVisible()
  expect(screen.getByText('None')).toBeVisible()
})
