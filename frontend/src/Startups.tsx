import { useEffect, useState } from 'react'
import { ApiError, type Api, type StartupMatch } from './api'
import { Outreach } from './Outreach'
import { about, companyName, peopleLinks } from './outreach'

function Row({ api, m, onApplied }: { api: Api; m: StartupMatch; onApplied: () => void }) {
  const [open, setOpen] = useState(false)
  const company = companyName(m.company) ?? 'the company'
  return (
    <li className="rounded-lg bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p><span className="font-medium">{company}</span> · {m.title}</p>
          <p className="text-sm text-slate-600">{about(m)}</p>
          <p className="text-xs text-slate-500">{[m.tier, m.location].filter(Boolean).join(' · ')}</p>
        </div>
        <div className="flex gap-2 text-sm">
          {m.url && <a href={m.url} target="_blank" rel="noreferrer" className="rounded-md border border-slate-300 px-3 py-1">Apply ↗</a>}
          <button onClick={() => setOpen(!open)} aria-expanded={open} className="rounded-md border border-slate-300 px-3 py-1">
            {open ? 'Close' : 'Draft a message'}
          </button>
          <button onClick={() => api.markApplied(m.job_id).then(onApplied).catch(() => undefined)}
                  className="rounded-md border border-slate-300 px-3 py-1">Mark applied</button>
        </div>
      </div>
      <p className="mt-2 text-sm">
        <span className="font-medium">Find the founders: </span>
        {peopleLinks(m, company).map(([label, href], i) => (
          <span key={href}>
            {i > 0 && ' · '}
            <a href={href} target="_blank" rel="noreferrer" className="underline">{label}</a>
          </span>
        ))}
      </p>
      {open && <Outreach api={api} job={{ company, title: m.title, skills: m.detail?.met ?? [] }} />}
    </li>
  )
}

export function Startups({ api }: { api: Api }) {
  const [matches, setMatches] = useState<StartupMatch[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.startups().then(setMatches)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not reach the server'))
  }, [api])

  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>
  if (!matches) return <p className="text-slate-600">Loading…</p>
  if (!matches.length) return <p className="text-slate-600">No startup matches yet. Upload a resume, or check back after the next crawl.</p>
  return (
    <div className="max-w-3xl space-y-3">
      <p className="text-sm text-slate-600">
        Jobs you match at YC startups and companies hiring on Hacker News. At a small company, a short note to a
        founder often gets read. Find them on LinkedIn and copy a draft.
      </p>
      <ol className="space-y-3">
        {matches.map((m) => (
          <Row key={m.job_id} api={api} m={m} onApplied={() => setMatches(matches.filter((x) => x.job_id !== m.job_id))} />
        ))}
      </ol>
    </div>
  )
}
