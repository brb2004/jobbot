// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Api, Match } from './api'
import { ReachOut } from './ReachOut'

afterEach(cleanup)
const match: Match = {
  job_id: 'j1', title: 'Backend Engineer', score: 0.8, tier: 'Strong match', company: 'acme', location: null,
  years_note: null, url: null, detail: { met: ['Python'], missing: [] } as unknown as Match['detail'],
}
const fakeApi = (matches: Match[]) =>
  ({ matches: vi.fn().mockResolvedValue(matches), getLinks: vi.fn().mockResolvedValue(null) }) as unknown as Api

describe('reach out tab', () => {
  it('opens drafts for the picked match, with a link to LinkedIn', async () => {
    render(<ReachOut api={fakeApi([match])} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Draft a message' }))
    expect(screen.getByLabelText('Connection note')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Open LinkedIn ↗' }).getAttribute('href')).toBe('https://www.linkedin.com/')
    expect(screen.getByRole('link', { name: 'Founder' }).getAttribute('href')).toContain('Acme%20founder')
  })

  it('asks for a resume when there are no matches', async () => {
    render(<ReachOut api={fakeApi([])} />)
    expect(await screen.findByText(/Upload a resume/)).toBeTruthy()
  })
})
