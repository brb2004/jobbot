import { useCallback, useState } from 'react'
import type { Api } from './api'
import { about, companyName, officerLinks, peopleLinks, raisedLine } from './outreach'
import { ReachRow } from './ReachRow'
import { useMatches } from './useMatches'

const KINDS = [
  { id: 'yc', label: 'YC & HN', blurb: 'Jobs you match at YC startups and companies hiring on Hacker News.' },
  { id: 'funded', label: 'Just funded', blurb: 'Jobs you match at tech companies that filed a fundraise with the SEC in the last 6 months.' },
] as const

function Status({ error, empty }: { error: string | null; empty: string }) {
  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>
  return <p className="text-slate-600">{empty}</p>
}

function YcList({ api }: { api: Api }) {
  const { matches, error, drop } = useMatches(useCallback(() => api.startups(), [api]))
  if (error || !matches?.length) return <Status error={error} empty={matches ? 'No startup matches yet.' : 'Loading…'} />
  return (
    <ol className="space-y-3">
      {matches.map((m) => {
        const company = companyName(m.company) ?? 'the company'
        return <ReachRow key={m.job_id} api={api} m={m} company={company} about={about(m)} people={peopleLinks(m, company)} onApplied={() => drop(m.job_id)} />
      })}
    </ol>
  )
}

function FundedList({ api }: { api: Api }) {
  const { matches, error, drop } = useMatches(useCallback(() => api.funded(), [api]))
  if (error || !matches?.length) return <Status error={error} empty={matches ? 'No recently funded matches yet.' : 'Loading…'} />
  return (
    <ol className="space-y-3">
      {matches.map((m) => {
        const company = companyName(m.company) ?? 'the company'
        return <ReachRow key={m.job_id} api={api} m={m} company={company} about={raisedLine(m)} people={officerLinks(m, company)} onApplied={() => drop(m.job_id)} />
      })}
    </ol>
  )
}

export function Startups({ api }: { api: Api }) {
  const [kind, setKind] = useState<(typeof KINDS)[number]['id']>('yc')
  return (
    <div className="max-w-3xl space-y-3">
      <div role="tablist" className="flex gap-2 text-sm">
        {KINDS.map((k) => (
          <button key={k.id} role="tab" aria-selected={kind === k.id} onClick={() => setKind(k.id)}
                  className={`rounded-md px-3 py-1 ${kind === k.id ? 'bg-slate-900 text-white' : 'border border-slate-300'}`}>
            {k.label}
          </button>
        ))}
      </div>
      <p className="text-sm text-slate-600">
        {KINDS.find((k) => k.id === kind)?.blurb} At a small company, a short note to a founder often gets read.
      </p>
      {kind === 'yc' ? <YcList api={api} /> : <FundedList api={api} />}
    </div>
  )
}
