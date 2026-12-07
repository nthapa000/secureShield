import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'

type Action = {
  id: string
  step: number
  agent: string
  tool: string
  status: string
  guardrailId: string | null
  reason: string | null
  confidence: string | null
  requiredRole: string | null
  output: { proposal?: string; amount?: number } | null
}
type Run = { runId: string; status: string; steps: number; actions: Action[] }

const GOALS = [
  ['claim.event', 'Claim event (intake, then eligibility)'],
  ['demo_unsafe_approve', 'Demo: agent tries to approve (blocked G4)'],
]

// One step of a run: agent, tool, status and, when blocked, the guardrail id.
function StepRow({ action }: { action: Action }) {
  return (
    <li>
      <div className="step-head">
        <strong>
          {action.step}. {action.agent}
        </strong>
        <code className="tool">{action.tool}</code>
        <span className={`badge s-${action.status}`}>
          {action.status}
          {action.guardrailId && <> · {action.guardrailId}</>}
        </span>
      </div>
      {(action.confidence || action.requiredRole) && (
        <div className="step-meta">
          {action.confidence && <>confidence {action.confidence}</>}
          {action.confidence && action.requiredRole && ' · '}
          {action.requiredRole && <>needs {action.requiredRole}</>}
        </div>
      )}
      {action.reason && <div className="step-meta">{action.reason}</div>}
    </li>
  )
}

// Agents console: start a run, see its timeline, decide proposals waiting for a person.
export function AgentsPage() {
  const client = useQueryClient()
  const [goal, setGoal] = useState('claim.event')
  const [claimNo, setClaimNo] = useState('CL-26-0388')
  const [run, setRun] = useState<Run | null>(null)
  const refresh = () => client.invalidateQueries({ queryKey: ['agent-actions'] })

  const start = useMutation({
    mutationFn: () =>
      api<Run>('/agents/runs', { method: 'POST', body: JSON.stringify({ goal, claimNo }) }),
    onSuccess: (data) => {
      setRun(data)
      refresh()
    },
  })
  const pending = useQuery({
    queryKey: ['agent-actions', 'proposed'],
    queryFn: () => api<{ items: Action[] }>('/agents/actions?status=proposed'),
  })
  const blocked = useQuery({
    queryKey: ['agent-actions', 'blocked'],
    queryFn: () => api<{ items: Action[] }>('/agents/actions?status=blocked'),
  })
  const decide = useMutation({
    mutationFn: (input: { id: string; decision: string }) =>
      api(`/agents/actions/${input.id}/decision`, {
        method: 'POST',
        body: JSON.stringify({ decision: input.decision }),
      }),
    onSuccess: refresh,
  })

  if (pending.isLoading || blocked.isLoading) return <Loader />
  const error = start.error ?? decide.error ?? pending.error ?? blocked.error

  return (
    <section>
      <div className="page-head">
        <h1>Agents console</h1>
        <p>Run AI-C agents on a claim event, follow each step, and decide what they propose.</p>
      </div>
      {error && <ErrorBanner message={error.message} />}
      {/* Run form */}
      <div className="card">
        <h2>Start a run</h2>
        <div className="row">
          <select value={goal} onChange={(event) => setGoal(event.target.value)}>
            {GOALS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
          <input
            value={claimNo}
            onChange={(event) => setClaimNo(event.target.value)}
            placeholder="Claim number"
          />
          <button onClick={() => start.mutate()} disabled={start.isPending}>
            Run
          </button>
        </div>
      </div>
      {/* Timeline of the last run */}
      {run && (
        <div className="card">
          <h2>
            Timeline <span className={`badge s-${run.status}`}>{run.status}</span>{' '}
            <small>{run.steps} steps</small>
          </h2>
          <ol className="timeline">
            {run.actions.map((action) => (
              <StepRow key={action.id} action={action} />
            ))}
          </ol>
        </div>
      )}
      {/* Approval queue */}
      <h2 className="section-title">Waiting for a decision</h2>
      {pending.data?.items.length === 0 && <p className="empty-state">Nothing is waiting.</p>}
      {pending.data?.items.map((action) => (
        <div className="card" key={action.id}>
          <div className="step-head row">
            <strong>{action.output?.proposal}</strong>
            {action.output?.amount ? <strong>{formatInr(action.output.amount)}</strong> : null}
            <span className="badge s-proposed">proposed</span>
          </div>
          <div className="muted">
            {action.agent} · confidence {action.confidence} · needs{' '}
            <span className="badge purple">{action.requiredRole}</span>
          </div>
          <p>{action.reason}</p>
          <div className="row">
            <button
              className="success"
              onClick={() => decide.mutate({ id: action.id, decision: 'approve' })}
            >
              Approve
            </button>
            <button
              className="danger"
              onClick={() => decide.mutate({ id: action.id, decision: 'reject' })}
            >
              Reject
            </button>
          </div>
        </div>
      ))}
      {/* Blocked attempts */}
      <h2 className="section-title">Blocked attempts</h2>
      {blocked.data?.items.length === 0 && <p className="empty-state">No blocked attempts.</p>}
      {blocked.data && blocked.data.items.length > 0 && (
        <div className="card">
          <ul className="timeline">
            {blocked.data.items.map((action) => (
              <StepRow key={action.id} action={action} />
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
