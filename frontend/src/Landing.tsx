import { Examples } from './LandingExamples'

const HIDDEN = [
  ['Senior roles you can’t get yet', 'Read from titles, stated years, and “looking for a senior…” in the summary.'],
  ['Hybrid jobs labeled remote', 'The workplace type wins over a stray remote flag.'],
  ['Remote jobs for another country', '“Remote - Brazil” doesn’t show up for someone in Dallas.'],
  ['Degree walls', 'Set your education and jobs that strictly require more are hidden. “Or equivalent experience” never is.'],
]

export function Landing({ onSignup, onLogin }: { onSignup: () => void; onLogin: () => void }) {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between px-4 py-3 sm:px-6">
        <span className="font-semibold">SkillFit</span>
        <button onClick={onLogin} className="text-sm text-slate-600 underline">Log in</button>
      </header>
      <main className="mx-auto max-w-3xl space-y-12 px-4 pb-16 pt-8 sm:px-6">
        <section className="space-y-4 text-center">
          <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
            Upload your resume. See which tech jobs actually fit you, and why.
          </h1>
          <p className="text-slate-600">
            SkillFit reads 100,000+ open jobs from 2,300+ companies every two days and ranks them against your skills.
            Every match shows what you have and what you’re missing. No made-up “95% match” scores.
          </p>
          <button onClick={onSignup} className="rounded-md bg-slate-900 px-5 py-2.5 font-medium text-white">
            Get my matches
          </button>
          <p className="text-xs text-slate-500">Free. Matching runs on our own server: your resume never goes to an AI service.</p>
        </section>
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">What a match list looks like</h2>
          <Examples />
        </section>
        <section className="space-y-3">
          <h2 className="text-lg font-semibold">What it filters out</h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {HIDDEN.map(([head, body]) => (
              <li key={head} className="rounded-lg bg-white p-4 shadow-sm">
                <p className="font-medium">{head}</p>
                <p className="text-sm text-slate-600">{body}</p>
              </li>
            ))}
          </ul>
        </section>
        <section className="space-y-3 text-center">
          <p className="text-slate-700">Your top new matches by email each week. Unsubscribe in one click.</p>
          <button onClick={onSignup} className="rounded-md bg-slate-900 px-5 py-2.5 font-medium text-white">
            Get my matches
          </button>
        </section>
      </main>
      <footer className="pb-8 text-center text-xs text-slate-500">
        <a href="/privacy" className="underline">Privacy</a>
      </footer>
    </div>
  )
}
