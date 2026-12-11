// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Api, Issue } from './api'
import { Contribute } from './Contribute'

afterEach(cleanup)
const issue: Issue = {
  id: 1, title: 'Add a --json flag to the CLI', url: 'https://github.com/o/r/issues/1', repo: 'o/r', stars: 1234,
  language: 'Python', labels: ['good first issue'], comments: 1, updated_at: new Date().toISOString(),
  have: ['Python'], missing: ['FastAPI'],
}
const fakeApi = (issues: Issue[]) => ({ issues: vi.fn().mockResolvedValue(issues) }) as unknown as Api

describe('contribute', () => {
  it('lists issues with what you have and what is new to you', async () => {
    render(<Contribute api={fakeApi([issue])} />)
    expect((await screen.findByRole('link', { name: issue.title })).getAttribute('href')).toBe(issue.url)
    expect(screen.getByText(/o\/r · Python · ★ 1,234 · updated today · 1 comment/)).toBeTruthy()
    expect(screen.getByText('FastAPI')).toBeTruthy()
  })

  it('says so when nothing fits', async () => {
    render(<Contribute api={fakeApi([])} />)
    expect(await screen.findByText(/No issues fit your skills yet/)).toBeTruthy()
  })
})
