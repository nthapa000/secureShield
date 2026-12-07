import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import type { Proposal } from './types'

// Page title and one-line description shared by every state of the list.
function ProposalsHeader() {
  return (
    <div className="page-head">
      <h1>Referred proposals</h1>
      <p>Proposals the rules referred to an underwriter. Review the reasons, then accept or decline.</p>
    </div>
  )
}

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
  if (proposals.data.items.length === 0)
    return (
      <section>
        <ProposalsHeader />
        <p className="empty-state">No referred proposals.</p>
      </section>
    )
  return (
    <section>
      <ProposalsHeader />
      {decide.isError && <ErrorBanner message={decide.error.message} />}
      {proposals.data.items.map((proposal) => (
        <div className="card" key={proposal.proposalId}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <div className="row">
              <strong>{proposal.quoteRef}</strong>
              <span className="muted">{proposal.planId}</span>
              <span className={`badge s-${proposal.status}`}>{proposal.status}</span>
            </div>
            <strong>{formatInr(proposal.totalPayable)}</strong>
          </div>
          <ul className="reason-list">
            {proposal.reasons.map((reason) => (
              <li key={reason.rule + reason.member}>{reason.message}</li>
            ))}
          </ul>
          <div className="row">
            {(['ACCEPTED', 'DECLINED'] as const).map((decision) => (
              <button
                key={decision}
                className={decision === 'ACCEPTED' ? 'success' : 'danger'}
                disabled={decide.isPending}
                onClick={() => decide.mutate({ id: proposal.proposalId, decision })}
              >
                {decision === 'ACCEPTED' ? 'Accept' : 'Decline'}
              </button>
            ))}
          </div>
        </div>
      ))}
    </section>
  )
}
