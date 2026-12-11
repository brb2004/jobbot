import { describe, expect, it } from 'vitest'
import { NOTE_LIMIT, connectionNote, followUp, list, searchUrl } from './outreach'

const links = { linkedin: null, github: 'https://github.com/me', website: null }
const facts = { company: 'Acme', title: 'Backend Engineer', skills: ['Python', 'PostgreSQL', 'Docker', 'Kubernetes'], links }

describe('outreach drafts', () => {
  it('writes a connection note under LinkedIn’s limit with skills and a link', () => {
    const note = connectionNote(facts)
    expect(note).toBe('Hi! I saw Acme is hiring a Backend Engineer. I work with Python, PostgreSQL and Docker ' +
      '(projects: https://github.com/me). Would you be open to a quick chat about the team?')
    expect(note.length).toBeLessThanOrEqual(NOTE_LIMIT)
  })

  it('drops detail rather than going over the limit', () => {
    const long = { ...facts, title: 'Senior Staff Platform Infrastructure Reliability Engineer, Developer Productivity '.repeat(2) }
    expect(connectionNote(long).length).toBeLessThanOrEqual(NOTE_LIMIT)
  })

  it('uses "an" before vowels and works without skills or links', () => {
    expect(connectionNote({ ...facts, title: 'AI Engineer', skills: [], links: null }))
      .toBe('Hi! I saw Acme is hiring an AI Engineer. Would you be open to a quick chat about the team?')
  })

  it('never apologizes for gaps in the follow-up', () => {
    const msg = followUp(facts)
    expect(msg).toContain('Python, PostgreSQL, Docker and Kubernetes, and you can see my work at https://github.com/me')
    expect(msg).not.toMatch(/missing|lack|don't have|not yet/i)
  })

  it('builds LinkedIn people searches for the user to open', () => {
    expect(searchUrl('Acme Inc', 'founder'))
      .toBe('https://www.linkedin.com/search/results/people/?keywords=Acme%20Inc%20founder')
    expect(list(['A', 'B', 'C'])).toBe('A, B and C')
  })
})
