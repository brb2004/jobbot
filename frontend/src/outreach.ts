import type { FundedMatch, Links, StartupMatch } from './api'

export const NOTE_LIMIT = 300
export const LINKEDIN = 'https://www.linkedin.com/'
const PEOPLE = 'https://www.linkedin.com/search/results/people/?keywords='
export const ROLES = [
  ['Founder', 'founder'],
  ['Engineering manager', 'engineering manager'],
  ['Recruiter', 'recruiter'],
] as const

export type Facts = { company: string; title: string; skills: string[]; links: Links | null }

export const searchUrl = (company: string, role: string) => PEOPLE + encodeURIComponent(`${company} ${role}`)

const article = (word: string) => (/^[aeiou]/i.test(word) ? 'an' : 'a')
const showcase = (links: Links | null) => links?.github ?? links?.website ?? null

export function list(items: string[]) {
  return items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`
}

function note(f: Facts, skills: string[], link: string | null) {
  const work = skills.length ? ` I work with ${list(skills)}${link ? ` (projects: ${link})` : ''}.` : ''
  return `Hi! I saw ${f.company} is hiring ${article(f.title)} ${f.title}.${work} ` +
    'Would you be open to a quick chat about the team?'
}

export function connectionNote(f: Facts) {
  const link = showcase(f.links)
  for (const count of [3, 2, 1, 0])
    for (const withLink of [link, null]) {
      const text = note(f, f.skills.slice(0, count), withLink)
      if (text.length <= NOTE_LIMIT) return text
    }
  return note(f, [], null).slice(0, NOTE_LIMIT)
}

export function followUp(f: Facts) {
  const link = showcase(f.links)
  const work = f.skills.length
    ? `I've been building with ${list(f.skills.slice(0, 4))}${link ? `, and you can see my work at ${link}` : ''}.`
    : link ? `You can see my work at ${link}.` : ''
  return [
    'Hi,',
    `I came across the ${f.title} opening at ${f.company} and wanted to reach out directly.`,
    work,
    'Would you be open to a 15-minute call, or could you point me to the right person on the team?',
    'Thanks for your time!',
  ].filter(Boolean).join('\n\n')
}

export const companyName = (c: string | null) =>
  c ? (/[A-Z\s]/.test(c) ? c : c.charAt(0).toUpperCase() + c.slice(1)) : null

export function about(m: StartupMatch) {
  if (m.source === 'hn') return 'From Hacker News "Who is hiring?"'
  const size = m.team_size ? `${m.team_size} ${m.team_size === 1 ? 'person' : 'people'}` : null
  return [m.batch ? `YC ${m.batch}` : 'YC', size, m.one_liner].filter(Boolean).join(' · ')
}

const YC_PAGE = 'https://www.ycombinator.com/companies/'
const GOOGLE = 'https://www.google.com/search?q='

export function peopleLinks(m: StartupMatch, company: string): [string, string][] {
  const found: [string, string][] = []
  if (m.yc_slug) found.push(['Founders on YC', YC_PAGE + encodeURIComponent(m.yc_slug)])
  if (m.source === 'hn' && m.url) found.push(['HN post', m.url])
  if (m.contact_email) found.push([m.contact_email, `mailto:${m.contact_email}`])
  found.push(['Founders on LinkedIn (Google)', GOOGLE + encodeURIComponent(`"${company}" founder site:linkedin.com/in`)])
  return found
}

export function money(n: number) {
  if (n >= 1_000_000) return `$${(n / 1_000_000).toFixed(1).replace(/\.0$/, '')}M`
  return `$${Math.round(n / 1_000)}K`
}

export function raisedLine(m: FundedMatch) {
  const when = m.filed_on ? new Date(`${m.filed_on}T00:00:00`).toLocaleDateString('en-US', { month: 'short', year: 'numeric' }) : null
  return [m.raised ? `Raised ${money(m.raised)}` : 'Raised money', when && `filed ${when}`].filter(Boolean).join(' · ')
}

export function officerLinks(m: FundedMatch, company: string): [string, string][] {
  const found: [string, string][] = m.officers.map((o) => [
    o.role ? `${o.name} (${o.role})` : o.name,
    GOOGLE + encodeURIComponent(`"${o.name}" "${company}" site:linkedin.com/in`),
  ])
  if (m.filing_url) found.push(['SEC filing', m.filing_url])
  return found
}
