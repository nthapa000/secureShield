import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import type { Proposal } from './types'

// COULD: underwriters accept or decline referred proposals.
export function StaffProposalsPage() {
  const queryClient = useQueryClient()
  const proposals = useQuery({
    queryKey: ['staff-proposals'],
    queryFn: () => api<{ items: Proposal[] }>('/staff/proposals'),
  })
  const decide = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: string }) =>
      api(`/proposals/${id}/underwriter-decision`, {
        method: 'POST',
        body: JSON.stringify({
          decision,
          note: `Underwriter ${decision.toLowerCase()} after review`,
        }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['staff-proposals'] }),
  })
  if (proposals.isPending) return <Loader />
  if (proposals.isError) return <ErrorBanner message={proposals.error.message} />
  if (proposals.data.items.length === 0) return <p>No referred proposals.</p>
  return (
    <section>
      <h1>Referred proposals</h1>
      {decide.isError && <ErrorBanner message={decide.error.message} />}
      {proposals.data.items.map((proposal) => (
        <article key={proposal.proposalId} style={{ borderBottom: '1px solid #ddd', padding: 8 }}>
          <p>
            {proposal.quoteRef} · {proposal.planId} · {formatInr(proposal.totalPayable)}
          </p>
          <ul>
            {proposal.reasons.map((reason) => (
              <li key={reason.rule + reason.member}>{reason.message}</li>
            ))}
          </ul>
          {(['ACCEPTED', 'DECLINED'] as const).map((decision) => (
            <button
              key={decision}
              disabled={decide.isPending}
              onClick={() => decide.mutate({ id: proposal.proposalId, decision })}
            >
              {decision === 'ACCEPTED' ? 'Accept' : 'Decline'}
            </button>
          ))}
        </article>
      ))}
    </section>
  )
}
