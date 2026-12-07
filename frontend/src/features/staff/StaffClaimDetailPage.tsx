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
      <p>
        <Link to="/staff/claims">&larr; Back to the queue</Link>
      </p>
      <div className="page-head">
        <h1>
          Claim {claim.data.claimNo}{' '}
          <span className={`badge s-${claim.data.status}`}>{label(claim.data.status)}</span>
        </h1>
        <p>Check the documents and eligibility, then record the decision.</p>
      </div>
      <div className="two-col">
        {/* Left column: claim facts and documents */}
        <div>
          <div className="card">
            <h2>Claim facts</h2>
            {item ? (
              <dl className="facts">
                <dt>Customer</dt>
                <dd>{item.customerName}</dd>
                <dt>Plan</dt>
                <dd>{item.planName}</dd>
                <dt>Estimate</dt>
                <dd>{formatInr(item.estimate)}</dd>
                <dt>Waiting since</dt>
                <dd>{item.waitingSince}</dd>
              </dl>
            ) : (
              <p className="muted">This claim is not in the queue.</p>
            )}
          </div>
          <div className="card">
            <h2>Documents</h2>
            <ul className="doc-list">
              {claim.data.documents.map((doc) => (
                <li key={doc.type}>
                  <span>{label(doc.type)}</span>
                  <span className={`badge s-${doc.status}`}>{label(doc.status)}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
        {/* Right column: eligibility and the decision form */}
        <div>
          {item && <EligibilityBox item={item} />}
          {item && <DecisionForm claimNo={claimNo} suggested={item.eligibility?.payable ?? 0} />}
        </div>
      </div>
    </section>
  )
}

// Eligibility result and the authority needed to decide.
function EligibilityBox({ item }: { item: StaffClaim }) {
  return (
    <div className="card">
      <h2>Eligibility</h2>
      {item.eligibility ? (
        <>
          <span className={`badge ${item.eligibility.eligible ? 'green' : 'red'}`}>
            {item.eligibility.eligible ? 'Eligible' : 'Not eligible'}
          </span>
          <div className="muted" style={{ marginTop: 8 }}>
            Payable
          </div>
          <div className="big-amount">{formatInr(item.eligibility.payable)}</div>
          <ul className="reason-list">
            {item.eligibility.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </>
      ) : (
        <p className="muted">The eligibility check has not run yet (documents pending).</p>
      )}
      <p>
        Required authority:{' '}
        <span
          className={`badge ${item.requiredAuthority === 'SENIOR_CLAIMS_MANAGER' ? 'purple' : ''}`}
        >
          {label(item.requiredAuthority)}
        </span>
      </p>
    </div>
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
    <form onSubmit={submit} className="card">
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
      <button
        type="submit"
        className={decision === 'REJECT' ? 'danger' : 'success'}
        disabled={decide.isPending}
      >
        Save decision
      </button>
      {decide.isSuccess && (
        <p role="status" className="success-note">
          Decision saved: {label(decide.data.status)}.
        </p>
      )}
      {decide.isError && <ErrorBanner message={decide.error.message} />}
    </form>
  )
}
