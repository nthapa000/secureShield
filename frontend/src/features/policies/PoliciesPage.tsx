import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { showDate, type Policy } from '../proposal/types'

// My policies: one card per policy with status, period, renewal and free-look.
export function PoliciesPage() {
  const policies = useQuery({
    queryKey: ['policies'],
    queryFn: () => api<{ items: Policy[] }>('/policies'),
  })
  if (policies.isPending) return <Loader />
  if (policies.isError) return <ErrorBanner message={policies.error.message} />
  if (policies.data.items.length === 0)
    return (
      <p>
        You have no policies yet. <Link to="/plans">Compare plans</Link>.
      </p>
    )
  return (
    <section>
      <h1>My policies</h1>
      {policies.data.items.map((policy) => (
        <PolicyCard key={policy.policyNo} policy={policy} />
      ))}
    </section>
  )
}

// A policy summary card.
function PolicyCard({ policy }: { policy: Policy }) {
  return (
    <article style={{ border: '1px solid #ddd', padding: 12, marginBottom: 12 }}>
      <h2 style={{ margin: 0 }}>
        <Link to={`/policies/${policy.policyNo}`}>{policy.planName}</Link>{' '}
        <small>
          {policy.insurer} · {policy.policyNo}
        </small>
      </h2>
      <p>
        <strong>{policy.statusLabel}</strong> · Cover {formatInr(policy.coverAmount)} · Premium{' '}
        {formatInr(policy.premiumPaid)}
      </p>
      <p>
        {showDate(policy.startDate)} to {showDate(policy.endDate)} · Members:{' '}
        {policy.members.map((member) => member.fullName).join(', ')}
      </p>
      {policy.canCancel && <p>Free-look ends on {showDate(policy.freeLookEnd)}.</p>}
      {policy.status === 'ACTIVE' && <p>Renewal due in {policy.renewal.daysToRenewal} days.</p>}
      {policy.status === 'GRACE' && (
        <p>In grace period until {showDate(policy.renewal.graceEnd)}. Renew to stay covered.</p>
      )}
      {policy.renewal.renewNowAvailable && (
        <Link to={`/policies/${policy.policyNo}`}>Renew now</Link>
      )}
    </article>
  )
}
