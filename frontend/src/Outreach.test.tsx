// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Api } from './api'
import { Outreach } from './Outreach'

afterEach(cleanup)
const api = { getLinks: vi.fn().mockResolvedValue({ linkedin: null, github: 'https://github.com/me', website: null }) }
const job = { company: 'Acme', title: 'Backend Engineer', skills: ['Python'] }

describe('reach out panel', () => {
  it('links to LinkedIn searches and copies an edited note', async () => {
    const user = userEvent.setup()
    render(<Outreach api={api as unknown as Api} job={job} />)
    expect(screen.getByRole('link', { name: 'Founder' }).getAttribute('href')).toContain('keywords=Acme%20founder')
    const note = await screen.findByDisplayValue(/projects: https:\/\/github.com\/me/)
    await user.type(note, ' Thanks!')
    await user.click(screen.getAllByRole('button', { name: 'Copy' })[0])
    expect(await navigator.clipboard.readText()).toMatch(/team\? Thanks!$/)
    expect(screen.getByText('Copied ✓')).toBeTruthy()
  })
})
