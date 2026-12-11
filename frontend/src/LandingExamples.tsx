type Example = { title: string; where: string; tier: string; count: string; have: string; missing?: string; note?: string }

const EXAMPLES: Example[] = [
  { title: 'Software Engineer, New Grad', where: 'Consumer app · Remote - United States', tier: 'Strong match',
    count: '5 of 5 skills', have: 'React, TypeScript, SQL, Python, LLMs & Generative AI' },
  { title: 'Quality Engineer II', where: 'Health tech · Remote', tier: 'Worth applying', count: '6 of 9 skills',
    have: 'Git, JavaScript, TypeScript, Python, CI/CD, APIs', missing: 'Playwright, C#', note: 'asks for 1+ years' },
  { title: 'Machine Learning Engineer', where: 'Fintech · Remote - North America', tier: 'Strong match',
    count: '5 of 5 skills', have: 'Docker, Kubernetes, CI/CD, APIs, Python',
    note: 'pay ($175k+) usually means ~3+ years' },
]
const BADGE: Record<string, string> = {
  'Strong match': 'bg-green-100 text-green-800',
  'Worth applying': 'bg-amber-100 text-amber-800',
}

export function Examples() {
  return (
    <ol className="space-y-3" aria-label="Example matches">
      {EXAMPLES.map((e, i) => (
        <li key={e.title} className="rounded-lg bg-white p-4 text-left shadow-sm">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm text-slate-400">#{i + 1}</span>
            <span className="font-medium">{e.title}</span>
            <span className={`rounded-full px-2 py-0.5 text-xs ${BADGE[e.tier]}`}>{e.tier}</span>
            <span className="text-xs text-slate-600">{e.count}</span>
            {e.note && <span className="text-xs text-amber-700">{e.note}</span>}
          </div>
          <p className="text-sm text-slate-500">{e.where}</p>
          <p className="text-sm"><span className="font-medium">You have: </span>{e.have}</p>
          {e.missing && <p className="text-sm"><span className="font-medium">Missing: </span>{e.missing}</p>}
        </li>
      ))}
    </ol>
  )
}
