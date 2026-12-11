// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Landing } from './Landing'

afterEach(cleanup)

describe('landing', () => {
  it('shows example matches and sends visitors to sign up or log in', async () => {
    const onSignup = vi.fn()
    const onLogin = vi.fn()
    render(<Landing onSignup={onSignup} onLogin={onLogin} />)
    expect(screen.getByRole('list', { name: 'Example matches' }).children).toHaveLength(3)
    await userEvent.click(screen.getAllByRole('button', { name: 'Get my matches' })[0])
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }))
    expect(onSignup).toHaveBeenCalledOnce()
    expect(onLogin).toHaveBeenCalledOnce()
  })
})
