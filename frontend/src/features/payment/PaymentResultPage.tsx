import { Link, useLocation } from 'react-router-dom'
import { formatInr } from '../../app/money'
import { showDate, type PaymentResult } from '../proposal/types'

// Result of the payment page: policy issued, or a failure with Retry.
export function PaymentResultPage() {
  const state = useLocation().state as { result?: PaymentResult; proposalId?: string } | null
  const result = state?.result
  if (!result)
    return (
      <p>
        No payment to show. See <Link to="/policies">My policies</Link>.
      </p>
    )
  if (result.status === 'FAILED' || !result.policy)
    return (
      <section>
        <h1>Payment failed</h1>
        <p role="alert">{result.failureReason}</p>
        <Link to={`/payment/${state?.proposalId}`}>Retry payment</Link>
      </section>
    )
  const policy = result.policy
  return (
    <section>
      <h1>Your policy is issued</h1>
      <p>
        Policy number <strong>{policy.policyNo}</strong>. Paid {formatInr(result.amount)} (
        {result.gatewayRef}).
      </p>
      <p>
        Cover from {showDate(policy.startDate)} to {showDate(policy.endDate)}. Free-look ends on{' '}
        {showDate(policy.freeLookEnd)}.
      </p>
      <Link to={`/policies/${policy.policyNo}`}>View policy</Link>
    </section>
  )
}
