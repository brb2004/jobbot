// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Api, FundedMatch, StartupMatch } from './api'
import { about, money, officerLinks, peopleLinks, raisedLine } from './outreach'
import { Startups } from './Startups'

afterEach(cleanup)
const yc: StartupMatch = {
  job_id: 'j1', title: 'Backend Engineer', score: 0.8, tier: 'Strong match', company: 'clera', location: 'Remote',
  years_note: null, url: 'https://jobs.example/1', detail: { met: ['Python'], missing: [] } as unknown as StartupMatch['detail'],
  source: 'yc', batch: 'W24', team_size: 12, one_liner: 'AI recruiting', yc_slug: 'clera', contact_email: null,
}
const hn: StartupMatch = {
  ...yc, job_id: 'j2', company: 'Acme', source: 'hn', batch: null, team_size: null, one_liner: null, yc_slug: null,
  url: 'https://news.ycombinator.com/item?id=1', contact_email: 'founder@acme.io',
}
const funded: FundedMatch = {
  ...yc, job_id: 'j3', company: 'Acme Robotics', legal_name: 'Acme Robotics, Inc.', raised: 4_200_000,
  filed_on: '2026-11-20', officers: [{ name: 'Jane Doe', role: 'CEO' }], filing_url: 'https://www.sec.gov/x/',
}
const fakeApi = (matches: StartupMatch[], raised: FundedMatch[] = []) =>
  ({
    startups: vi.fn().mockResolvedValue(matches),
    funded: vi.fn().mockResolvedValue(raised),
    getLinks: vi.fn().mockResolvedValue(null),
    markApplied: vi.fn().mockResolvedValue(undefined),
  }) as unknown as Api

describe('startups tab', () => {
  it('describes yc companies by batch, size and pitch, and hn posts by where they came from', () => {
    expect(about(yc)).toBe('YC W24 · 12 people · AI recruiting')
    expect(about(hn)).toBe('From Hacker News "Who is hiring?"')
    expect(about({ ...yc, batch: null, team_size: 1, one_liner: null })).toBe('YC · 1 person')
  })

  it('points yc rows at the founders on their yc page and hn rows at the post and its email', () => {
    expect(peopleLinks(yc, 'Clera').map(([label]) => label)).toEqual(['Founders on YC', 'Founders on LinkedIn (Google)'])
    expect(peopleLinks(yc, 'Clera')[0][1]).toBe('https://www.ycombinator.com/companies/clera')
    expect(peopleLinks(hn, 'Acme').map(([, href]) => href)).toEqual([
      'https://news.ycombinator.com/item?id=1',
      'mailto:founder@acme.io',
      'https://www.google.com/search?q=%22Acme%22%20founder%20site%3Alinkedin.com%2Fin',
    ])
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

  it('writes raises in short money and names the month they were filed', () => {
    expect([money(4_200_000), money(3_000_000), money(750_000)]).toEqual(['$4.2M', '$3M', '$750K'])
    expect(raisedLine(funded)).toBe('Raised $4.2M · filed Nov 2026')
  })

  it('links each officer to a linkedin search and keeps the sec filing', () => {
    expect(officerLinks(funded, 'Acme Robotics')).toEqual([
      ['Jane Doe (CEO)', 'https://www.google.com/search?q=%22Jane%20Doe%22%20%22Acme%20Robotics%22%20site%3Alinkedin.com%2Fin'],
      ['SEC filing', 'https://www.sec.gov/x/'],
    ])
  })

  it('switches to the just funded list', async () => {
    render(<Startups api={fakeApi([yc], [funded])} />)
    await userEvent.click(screen.getByRole('tab', { name: 'Just funded' }))
    expect(await screen.findByText('Raised $4.2M · filed Nov 2026')).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Jane Doe (CEO)' })).toBeTruthy()
  })
})
