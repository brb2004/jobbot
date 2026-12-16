import { useState } from 'react'
import type { Api, Match } from './api'
import { Outreach } from './Outreach'

type Props = { api: Api; m: Match; company: string; about: string; people: [string, string][]; onApplied: () => void }

export function ReachRow({ api, m, company, about, people, onApplied }: Props) {
  const [open, setOpen] = useState(false)
  return (
    <li className="rounded-lg bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <p><span className="font-medium">{company}</span> · {m.title}</p>
          <p className="text-sm text-slate-600">{about}</p>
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
        {people.map(([label, href], i) => (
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
