import { useState } from 'react'
import { ApiError, type Api, type Occupation, type PreviewCard } from './api'

import { targets } from './occupations'

function Column({ label, rows, shared }: { label: string; rows: PreviewCard[]; shared: Set<string> }) {
  return (
    <div className="min-w-0">
      <h4 className="font-semibold">{label} ({rows.length})</h4>
      {!rows.length && <p className="mt-2 text-slate-600">No matches with these filters.</p>}
      <ol className="divide-y divide-slate-200">
        {rows.map((job, i) => (
          <li key={job.job_id} className="break-words py-3">
            <p className="font-medium">{i + 1}. {job.title || 'Untitled role'}</p>
            <p className="text-slate-600">{[job.company, job.location].filter(Boolean).join(' · ')}</p>
            <p className="mt-1 text-teal-800">{job.tier}{shared.has(job.job_id) && ' · Both lists'}</p>
            {job.reasons.length > 0 && <p className="text-slate-600">Ranking factors — {job.reasons.join(', ')}</p>}
          </li>
        ))}
      </ol>
    </div>
  )
}

export function Comparison({ api, id, target }: { api: Api; id: string; target: Occupation }) {
  const [data, setData] = useState<Awaited<ReturnType<Api['compareResume']>> | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function compare() {
    setBusy(true)
    setError('')
    try {
      setData(await api.compareResume(id, target))
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Could not load the comparison. Please retry.')
    } finally {
      setBusy(false)
    }
  }
  const current = new Set(data?.current.map(job => job.job_id))
  const shared = new Set(data?.preview.filter(job => current.has(job.job_id)).map(job => job.job_id))
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
      <button type="button" className="font-medium text-teal-800 underline" disabled={busy}
              onClick={() => data ? setData(null) : compare()}>
        {busy ? 'Comparing…' : data ? 'Close comparison' : 'Compare matches'}
      </button>
      <p className="mt-1 text-slate-600">Uses saved filters and the selected occupation. Viewing this preview keeps jobs marked as new.</p>
      {error && <p role="alert" className="mt-2 text-red-700">{error}</p>}
      {data && <>
        <p role="status" className="my-3">{shared.size} shared · {data.preview.length - shared.size} only in the preview</p>
        <div className="grid gap-4 sm:grid-cols-2">
          <Column label="Current" rows={data.current} shared={shared} />
          <Column label={targets[target]} rows={data.preview} shared={shared} />
        </div>
      </>}
    </div>
  )
}
