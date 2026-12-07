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
      {action.step}. {action.agent} · {action.tool} · <strong>{action.status}</strong>
      {action.guardrailId && <> ({action.guardrailId})</>}
      {action.reason && <> — {action.reason}</>}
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
      <h1>Agents console</h1>
      {error && <ErrorBanner message={error.message} />}
      <h2>Start a run</h2>
      <select value={goal} onChange={(event) => setGoal(event.target.value)}>
        {GOALS.map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>{' '}
      <input value={claimNo} onChange={(event) => setClaimNo(event.target.value)} />{' '}
      <button onClick={() => start.mutate()} disabled={start.isPending}>
        Run
      </button>
      {run && (
        <>
          <h2>
            Timeline ({run.status}, {run.steps} steps)
          </h2>
          <ol>
            {run.actions.map((action) => (
              <StepRow key={action.id} action={action} />
            ))}
          </ol>
        </>
      )}
      <h2>Waiting for a decision</h2>
      {pending.data?.items.length === 0 && <p>Nothing is waiting.</p>}
      <ul>
        {pending.data?.items.map((action) => (
          <li key={action.id}>
            {action.output?.proposal} {action.output?.amount ? formatInr(action.output.amount) : ''}{' '}
            · confidence {action.confidence} · needs {action.requiredRole}
            <p>{action.reason}</p>
            <button onClick={() => decide.mutate({ id: action.id, decision: 'approve' })}>
              Approve
            </button>{' '}
            <button onClick={() => decide.mutate({ id: action.id, decision: 'reject' })}>
              Reject
            </button>
          </li>
        ))}
      </ul>
      <h2>Blocked attempts</h2>
      {blocked.data?.items.length === 0 && <p>No blocked attempts.</p>}
      <ul>
        {blocked.data?.items.map((action) => (
          <StepRow key={action.id} action={action} />
        ))}
      </ul>
    </section>
  )
}
