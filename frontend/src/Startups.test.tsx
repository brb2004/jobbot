// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Api, StartupMatch } from './api'
import { about } from './outreach'
import { Startups } from './Startups'

afterEach(cleanup)
const yc: StartupMatch = {
  job_id: 'j1', title: 'Backend Engineer', score: 0.8, tier: 'Strong match', company: 'clera', location: 'Remote',
  years_note: null, url: 'https://jobs.example/1', detail: { met: ['Python'], missing: [] } as unknown as StartupMatch['detail'],
  source: 'yc', batch: 'W24', team_size: 12, one_liner: 'AI recruiting',
}
const hn: StartupMatch = { ...yc, job_id: 'j2', company: 'Acme', source: 'hn', batch: null, team_size: null, one_liner: null }
const fakeApi = (matches: StartupMatch[]) =>
  ({
    startups: vi.fn().mockResolvedValue(matches),
    getLinks: vi.fn().mockResolvedValue(null),
    markApplied: vi.fn().mockResolvedValue(undefined),
  }) as unknown as Api

describe('startups tab', () => {
  it('describes yc companies by batch, size and pitch, and hn posts by where they came from', () => {
    expect(about(yc)).toBe('YC W24 · 12 people · AI recruiting')
    expect(about(hn)).toBe('From Hacker News "Who is hiring?"')
    expect(about({ ...yc, batch: null, team_size: 1, one_liner: null })).toBe('YC · 1 person')
  })

  it('opens drafts for a startup match, with a founder search on LinkedIn', async () => {
    render(<Startups api={fakeApi([yc])} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Draft a message' }))
    expect(screen.getByLabelText('Connection note')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Founder' }).getAttribute('href')).toContain('Clera%20founder')
    expect(screen.getByRole('link', { name: 'Apply ↗' }).getAttribute('href')).toBe('https://jobs.example/1')
  })

  it('drops a match from the list once it is marked applied', async () => {
    const api = fakeApi([yc, hn])
    render(<Startups api={api} />)
    await userEvent.click((await screen.findAllByRole('button', { name: 'Mark applied' }))[0])
    expect(api.markApplied).toHaveBeenCalledWith('j1')
    expect(await screen.findAllByRole('button', { name: 'Mark applied' })).toHaveLength(1)
  })

  it('says when there are no startup matches yet', async () => {
    render(<Startups api={fakeApi([])} />)
    expect(await screen.findByText(/No startup matches yet/)).toBeTruthy()
  })
})
