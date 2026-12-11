import { useEffect, useState } from 'react'
import { ApiError, type Api, type Issue } from './api'

const DAY = 24 * 60 * 60 * 1000

function ago(stamp: string) {
  const days = Math.floor((Date.now() - new Date(stamp).getTime()) / DAY)
  return days <= 0 ? 'today' : days === 1 ? 'yesterday' : `${days} days ago`
}

function Skills({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null
  return <p className="text-sm"><span className="font-medium">{label}: </span>{items.join(', ')}</p>
}

export function Contribute({ api }: { api: Api }) {
  const [issues, setIssues] = useState<Issue[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.issues().then(setIssues)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not reach the server'))
  }, [api])

  if (error) return <p role="alert" className="text-sm text-red-600">{error}</p>
  if (!issues) return <p className="text-slate-600">Loading…</p>
  return (
    <div className="max-w-3xl space-y-3">
      <p className="text-sm text-slate-600">
        Open-source issues marked for newcomers, in active projects written in languages you know. A merged pull
        request is real engineering work you can point to.
      </p>
      {!issues.length && <p className="text-slate-600">No issues fit your skills yet. Check back after the next crawl.</p>}
      <ol className="space-y-3">
        {issues.map((i) => (
          <li key={i.id} className="rounded-lg bg-white p-4 shadow-sm">
            <a href={i.url} target="_blank" rel="noreferrer" className="font-medium underline">{i.title}</a>
            <p className="text-sm text-slate-500">
              {[i.repo, i.language, `★ ${i.stars.toLocaleString()}`, `updated ${ago(i.updated_at)}`,
                `${i.comments} comment${i.comments === 1 ? '' : 's'}`].filter(Boolean).join(' · ')}
            </p>
            <div className="mt-1 flex flex-wrap gap-1">
              {i.labels.map((l) => <span key={l} className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-700">{l}</span>)}
            </div>
            <Skills label="Project stack you know" items={i.have} />
            <Skills label="Project stack new to you" items={i.missing} />
          </li>
        ))}
      </ol>
    </div>
  )
}
