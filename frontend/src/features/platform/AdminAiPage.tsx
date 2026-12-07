import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'

type Switch = { module: string; enabled: boolean }
type Stats = {
  date: string
  byModule: { module: string; outcome: string; count: number }[]
  guardHits: Record<string, number>
  tokens: number
  costUsd: string
  p50LatencyMs: number
  p95LatencyMs: number
}

// Admin page: kill switch per AI module and today's AI numbers.
export function AdminAiPage() {
  const client = useQueryClient()
  const switches = useQuery({
    queryKey: ['ai-switches'],
    queryFn: () => api<{ items: Switch[] }>('/admin/ai-switches'),
  })
  const stats = useQuery({
    queryKey: ['ai-stats'],
    queryFn: () => api<Stats>('/admin/ai-stats'),
  })
  // Flip one switch, then reload the list.
  const flip = useMutation({
    mutationFn: (item: Switch) =>
      api(`/admin/ai-switches/${item.module}`, {
        method: 'PUT',
        body: JSON.stringify({ enabled: !item.enabled }),
      }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['ai-switches'] }),
  })

  if (switches.isLoading || stats.isLoading) return <Loader />
  const error = switches.error ?? stats.error ?? flip.error
  const data = stats.data

  return (
    <section>
      <h1>AI switches and stats</h1>
      {error && <ErrorBanner message={error.message} />}
      <h2>Switches</h2>
      <ul>
        {switches.data?.items.map((item) => (
          <li key={item.module}>
            {item.module}: {item.enabled ? 'on' : 'off'}{' '}
            <button onClick={() => flip.mutate(item)} disabled={flip.isPending}>
              Turn {item.enabled ? 'off' : 'on'}
            </button>
          </li>
        ))}
      </ul>
      <h2>Today ({data?.date})</h2>
      {data && data.byModule.length === 0 ? (
        <p>No AI requests yet today.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Module</th>
              <th>Outcome</th>
              <th>Requests</th>
            </tr>
          </thead>
          <tbody>
            {data?.byModule.map((row) => (
              <tr key={`${row.module}-${row.outcome}`}>
                <td>{row.module}</td>
                <td>{row.outcome}</td>
                <td>{row.count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {data && (
        <p>
          Tokens {data.tokens} · Cost USD {data.costUsd} · Latency p50 {data.p50LatencyMs} ms, p95{' '}
          {data.p95LatencyMs} ms · Guard hits:{' '}
          {Object.entries(data.guardHits)
            .map(([id, count]) => `${id} ${count}`)
            .join(', ') || 'none'}
        </p>
      )}
    </section>
  )
}
