import { useEffect, useState } from 'react'
import type { Api, Links } from './api'
import { LINKEDIN, NOTE_LIMIT, ROLES, connectionNote, followUp, searchUrl, type Facts } from './outreach'

const box = 'mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none'

function Draft({ label, start, limit }: { label: string; start: string; limit?: number }) {
  const [text, setText] = useState(start)
  const [copied, setCopied] = useState(false)
  const id = `draft-${label.toLowerCase().replace(/\W+/g, '-')}`

  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between">
        <label htmlFor={id} className="text-sm font-medium">{label}</label>
        <span className="flex items-center gap-2 text-xs">
          {limit && <span className={text.length > limit ? 'text-red-600' : 'text-slate-500'}>{text.length}/{limit}</span>}
          <button type="button" onClick={copy} className="rounded-md border border-slate-300 px-2 py-0.5">
            {copied ? 'Copied ✓' : 'Copy'}
          </button>
        </span>
      </div>
      <textarea id={id} rows={limit ? 3 : 10} className={box} value={text}
                onChange={(e) => { setText(e.target.value); setCopied(false) }} />
    </div>
  )
}

export function Outreach({ api, job }: { api: Api; job: Omit<Facts, 'links'> }) {
  const [links, setLinks] = useState<Links | null>(null)
  useEffect(() => {
    Promise.resolve().then(() => api.getLinks()).then(setLinks).catch(() => setLinks(null))
  }, [api])
  const facts = { ...job, links }

  return (
    <section aria-label={`Reach out at ${job.company}`} className="mt-3 space-y-3 rounded-md bg-slate-50 p-3">
      <p className="text-sm">
        <span className="font-medium">Find the right person: </span>
        {ROLES.map(([label, role], i) => (
          <span key={role}>
            {i > 0 && ' · '}
            <a href={searchUrl(job.company, role)} target="_blank" rel="noreferrer" className="underline">{label}</a>
          </span>
        ))}
        {' · '}
        <a href={LINKEDIN} target="_blank" rel="noreferrer" className="underline">Open LinkedIn ↗</a>
      </p>
      <Draft key={connectionNote(facts)} label="Connection note" start={connectionNote(facts)} limit={NOTE_LIMIT} />
      <Draft key={followUp(facts)} label="Follow-up message" start={followUp(facts)} />
      <p className="text-xs text-slate-500">Edit before sending. SkillFit never messages anyone for you.</p>
    </section>
  )
}
