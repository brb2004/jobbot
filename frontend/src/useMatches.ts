import { useEffect, useState } from 'react'
import { ApiError } from './api'

export function useMatches<T extends { job_id: string }>(load: () => Promise<T[]>) {
  const [matches, setMatches] = useState<T[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    load().then(setMatches)
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Could not reach the server'))
  }, [load])
  const drop = (id: string) => setMatches((now) => now && now.filter((m) => m.job_id !== id))
  return { matches, error, drop }
}
