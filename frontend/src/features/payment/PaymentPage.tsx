import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import type { PaymentResult, Proposal } from '../proposal/types'

type Method = 'UPI' | 'CARD' | 'NETBANKING'
const DETAIL_FIELD: Record<Method, string> = {
  UPI: 'upiId',
  CARD: 'cardNumber',
  NETBANKING: 'bank',
}
const TEST_DETAIL: Record<Method, string> = {
  UPI: 'neha.kulkarni@okbank',
  CARD: '4111111111111111',
  NETBANKING: 'SANDBOX',
}

// One Idempotency-Key per proposal for this browser tab; a new key only after a failure.
function paymentKey(proposalId: string, renew = false): string {
  const storageKey = `secureshield.payKey.${proposalId}`
  const saved = sessionStorage.getItem(storageKey)
  if (saved && !renew) return saved
  const fresh = crypto.randomUUID()
  sessionStorage.setItem(storageKey, fresh)
  return fresh
}

// Sandbox payment: order summary, method, free-look acknowledgement, Pay (charged once).
export function PaymentPage() {
  const { proposalId = '' } = useParams()
  const navigate = useNavigate()
  const [method, setMethod] = useState<Method>('UPI')
  const [detail, setDetail] = useState(TEST_DETAIL.UPI)
  const [freeLookSeen, setFreeLookSeen] = useState(false)
  const proposal = useQuery({
    queryKey: ['proposal', proposalId],
    queryFn: () => api<Proposal>(`/proposals/${proposalId}`),
  })
  const pay = useMutation({
    mutationFn: () =>
      api<PaymentResult>('/payments', {
        method: 'POST',
        headers: { 'Idempotency-Key': paymentKey(proposalId) },
        body: JSON.stringify({ proposalId, method, [DETAIL_FIELD[method]]: detail }),
      }),
    onSuccess: (result) => {
      if (result.status === 'FAILED') paymentKey(proposalId, true)
      navigate('/payment/result', { state: { result, proposalId } })
    },
  })

  if (proposal.isPending) return <Loader />
  if (proposal.isError) return <ErrorBanner message={proposal.error.message} />
  if (!proposal.data.canPay)
    return <ErrorBanner message="Only an accepted proposal can be paid for." />
  return (
    <section className="pay-panel">
      <div className="page-head">
        <h1>Payment</h1>
        <p>Review your order, choose a method and pay once.</p>
      </div>
      <p role="note" className="notice">
        Sandbox payment: no real money moves. Test UPI id: neha.kulkarni@okbank (use declined@okbank
        to see a failure).
      </p>
      <div className="card">
        <div className="muted">Total for one year</div>
        <div className="premium">{formatInr(proposal.data.totalPayable)}</div>
        <div className="policy-meta">
          <div>
            <span>Plan</span> <strong>{proposal.data.planId}</strong>
          </div>
          <div>
            <span>Cover</span> <strong>{formatInr(proposal.data.coverAmount)}</strong>
          </div>
          <div>
            <span>Quote</span> <strong>{proposal.data.quoteRef}</strong>
          </div>
        </div>
      </div>
      <fieldset>
        <legend>Method</legend>
        <div className="method-options">
          {(['UPI', 'CARD', 'NETBANKING'] as Method[]).map((option) => (
            <label key={option}>
              <input
                type="radio"
                checked={method === option}
                onChange={() => {
                  setMethod(option)
                  setDetail(TEST_DETAIL[option])
                }}
              />
              {option}
            </label>
          ))}
        </div>
        <input
          aria-label="Payment detail"
          value={detail}
          onChange={(e) => setDetail(e.target.value)}
        />
      </fieldset>
      <div className="declarations">
        <label>
          <input
            type="checkbox"
            checked={freeLookSeen}
            onChange={(e) => setFreeLookSeen(e.target.checked)}
          />
          I understand I can cancel within 30 days of issue (free-look) for a refund less the days
          of cover used.
        </label>
      </div>
      {pay.isError && <ErrorBanner message={pay.error.message} />}
      <div className="form-actions">
        <button onClick={() => pay.mutate()} disabled={pay.isPending || !freeLookSeen || !detail}>
          {pay.isPending ? 'Paying...' : `Pay ${formatInr(proposal.data.totalPayable)}`}
        </button>
      </div>
    </section>
  )
}
