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

// One small stat tile: label on top, big value below.
function StatTile({ name, value }: { name: string; value: string | number }) {
  return (
    <div className="stat-tile">
      <div className="stat-label">{name}</div>
      <div className="stat-value">{value}</div>
    </div>
  )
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
  // Total requests today across modules and outcomes.
  const totalRequests = data ? data.byModule.reduce((sum, row) => sum + row.count, 0) : 0
  const guardHits = data ? Object.entries(data.guardHits) : []

  return (
    <section>
      <div className="page-head">
        <h1>AI switches and stats</h1>
        <p>Turn each AI module on or off and watch today's requests, cost and guardrail hits.</p>
      </div>
      {error && <ErrorBanner message={error.message} />}
      {/* Kill switches */}
      <h2 className="section-title">Switches</h2>
      <table className="data-table">
        <thead>
          <tr>
            <th>Module</th>
            <th>State</th>
            <th>Switch</th>
          </tr>
        </thead>
        <tbody>
          {switches.data?.items.map((item) => (
            <tr key={item.module}>
              <td>
                <strong>{item.module}</strong>
              </td>
              <td>
                <span className={`badge ${item.enabled ? 'green' : 'red'}`}>
                  {item.enabled ? 'On' : 'Off'}
                </span>
              </td>
              <td>
                <button
                  className={`toggle ${item.enabled ? 'on' : ''}`}
                  onClick={() => flip.mutate(item)}
                  disabled={flip.isPending}
                  aria-label={`Turn ${item.module} ${item.enabled ? 'off' : 'on'}`}
                  title={`Turn ${item.enabled ? 'off' : 'on'}`}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {/* Today's numbers */}
      <h2 className="section-title">Today ({data?.date})</h2>
      {data && (
        <div className="stat-tiles">
          <StatTile name="Requests" value={totalRequests} />
          <StatTile name="Tokens" value={data.tokens} />
          <StatTile name="Cost (USD)" value={data.costUsd} />
          <StatTile name="Latency p50" value={`${data.p50LatencyMs} ms`} />
          <StatTile name="Latency p95" value={`${data.p95LatencyMs} ms`} />
        </div>
      )}
      <div className="two-col">
        <div>
          <h3>Outcomes</h3>
          {data && data.byModule.length === 0 ? (
            <p className="empty-state">No AI requests yet today.</p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Module</th>
                  <th>Outcome</th>
                  <th className="num">Requests</th>
                </tr>
              </thead>
              <tbody>
                {data?.byModule.map((row) => (
                  <tr key={`${row.module}-${row.outcome}`}>
                    <td>{row.module}</td>
                    <td>
                      <span className="badge">{row.outcome}</span>
                    </td>
                    <td className="num">{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        <div>
          <h3>Guard hits</h3>
          {guardHits.length === 0 ? (
            <p className="empty-state">No guard hits.</p>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Guard</th>
                  <th className="num">Hits</th>
                </tr>
              </thead>
              <tbody>
                {guardHits.map(([id, count]) => (
                  <tr key={id}>
                    <td>
                      <span className="badge red">{id}</span>
                    </td>
                    <td className="num">{count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </section>
  )
}
