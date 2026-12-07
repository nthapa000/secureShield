import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { label, type Claim, type StaffClaim } from '../claims/types'

// Claim decision: claim facts, eligibility from the queue, and the approve or reject form.
export function StaffClaimDetailPage() {
  const { claimNo = '' } = useParams()
  const claim = useQuery({
    queryKey: ['claim', claimNo],
    queryFn: () => api<Claim>(`/claims/${claimNo}`),
  })
  // Eligibility and required authority come with the queue item (MAIN_PLAN 9.2).
  const queue = useQuery({
    queryKey: ['staff-claims'],
    queryFn: () => api<{ items: StaffClaim[] }>('/staff/claims'),
  })
  if (claim.isPending || queue.isPending) return <Loader />
  if (claim.isError) return <ErrorBanner message={claim.error.message} />
  if (queue.isError) return <ErrorBanner message={queue.error.message} />
  const item = queue.data.items.find((entry) => entry.claimNo === claimNo)
  return (
    <section>
      <h1>Claim {claim.data.claimNo}</h1>
      <p>
        <strong>{label(claim.data.status)}</strong>
        {item &&
          ` · ${item.customerName} · ${item.planName} · estimate ${formatInr(item.estimate)}`}
      </p>
      <h2>Documents</h2>
      <ul>
        {claim.data.documents.map((doc) => (
          <li key={doc.type}>
            {label(doc.type)}: {label(doc.status)}
          </li>
        ))}
      </ul>
      {item ? <EligibilityBox item={item} /> : <p>This claim is not in the queue.</p>}
      {item && <DecisionForm claimNo={claimNo} suggested={item.eligibility?.payable ?? 0} />}
      <p>
        <Link to="/staff/claims">Back to the queue</Link>
      </p>
    </section>
  )
}

// Eligibility result and the authority needed to decide.
function EligibilityBox({ item }: { item: StaffClaim }) {
  return (
    <>
      <h2>Eligibility</h2>
      {item.eligibility ? (
        <>
          <p>
            {item.eligibility.eligible ? 'Eligible' : 'Not eligible'} · payable{' '}
            {formatInr(item.eligibility.payable)}
          </p>
          <ul>
            {item.eligibility.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </>
      ) : (
        <p>The eligibility check has not run yet (documents pending).</p>
      )}
      <p>Required authority: {label(item.requiredAuthority)}</p>
    </>
  )
}

// Approve or reject with an amount and a note; the API enforces authority (403).
function DecisionForm({ claimNo, suggested }: { claimNo: string; suggested: number }) {
  const queryClient = useQueryClient()
  const [decision, setDecision] = useState('APPROVE')
  const [amount, setAmount] = useState(String(suggested))
  const [reason, setReason] = useState('')
  const decide = useMutation({
    mutationFn: (body: object) =>
      api<{ status: string }>(`/claims/${claimNo}/decision`, {
        method: 'POST',
        body: JSON.stringify(body),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['claim', claimNo] })
      queryClient.invalidateQueries({ queryKey: ['staff-claims'] })
    },
  })
  // Reject always sends amount 0.
  const submit = (event: FormEvent) => {
    event.preventDefault()
    const finalAmount = decision === 'REJECT' ? 0 : Number(amount)
    decide.mutate({ decision, amount: finalAmount, reason })
  }
  return (
    <form onSubmit={submit} style={{ display: 'grid', gap: 8, maxWidth: 420 }}>
      <h2>Decision</h2>
      <label>
        Decision{' '}
        <select value={decision} onChange={(e) => setDecision(e.target.value)}>
          <option value="APPROVE">Approve</option>
          <option value="REJECT">Reject</option>
        </select>
      </label>
      {decision === 'APPROVE' && (
        <label>
          Amount (Rs){' '}
          <input
            type="number"
            min={0}
            step={1}
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </label>
      )}
      <label>
        Note <textarea value={reason} onChange={(e) => setReason(e.target.value)} required />
      </label>
      <button type="submit" disabled={decide.isPending}>
        Save decision
      </button>
      {decide.isSuccess && <p role="status">Decision saved: {label(decide.data.status)}.</p>}
      {decide.isError && <ErrorBanner message={decide.error.message} />}
    </form>
  )
}
