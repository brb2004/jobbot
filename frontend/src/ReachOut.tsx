import { useEffect, useState } from 'react'
import { ApiError, type Api, type Match } from './api'
import { Outreach } from './Outreach'
import { companyName } from './outreach'

export function ReachOut({ api }: { api: Api }) {
  const [matches, setMatches] = useState<Match[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState<string | null>(null)

  useEffect(() => {
    api.matches().then(setMatches)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not reach the server'))
  }, [api])

  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>
  if (!matches) return <p className="text-slate-600">Loading…</p>
  if (!matches.length) return <p className="text-slate-600">Upload a resume to get matches, then come back to reach out.</p>
  return (
    <div className="max-w-3xl space-y-3">
      <p className="text-sm text-slate-600">
        A short note to a founder or engineering manager often gets further than an application. Pick a match, find
        the right person on LinkedIn, and copy a draft.
      </p>
      <ol className="space-y-3">
        {matches.map((m) => {
          const company = companyName(m.company) ?? 'the company'
          return (
            <li key={m.job_id} className="rounded-lg bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span><span className="font-medium">{company}</span> · {m.title}</span>
                <button onClick={() => setOpen(open === m.job_id ? null : m.job_id)} aria-expanded={open === m.job_id}
                        className="rounded-md border border-slate-300 px-3 py-1 text-sm">
                  {open === m.job_id ? 'Close' : 'Draft a message'}
                </button>
              </div>
              {open === m.job_id && (
                <Outreach api={api} job={{ company, title: m.title, skills: m.detail?.met ?? [] }} />
              )}
            </li>
          )
        })}
      </ol>
    </div>
  )
}
