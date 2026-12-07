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
      <section>
        <div className="page-head">
          <h1>My policies</h1>
        </div>
        <p className="empty-state">
          You have no policies yet. <Link to="/plans">Compare plans</Link>.
        </p>
      </section>
    )
  return (
    <section>
      <div className="page-head">
        <h1>My policies</h1>
        <p>Your cover, renewal dates and free-look window in one place.</p>
      </div>
      {policies.data.items.map((policy) => (
        <PolicyCard key={policy.policyNo} policy={policy} />
      ))}
    </section>
  )
}

// A policy summary card.
function PolicyCard({ policy }: { policy: Policy }) {
  return (
    <article>
      <div className="card-head">
        <h2>
          <Link to={`/policies/${policy.policyNo}`}>{policy.planName}</Link>{' '}
          <small>
            {policy.insurer} · {policy.policyNo}
          </small>
        </h2>
        <span className={`badge s-${policy.status}`}>{policy.statusLabel}</span>
      </div>
      <div className="policy-meta">
        <div>
          <span>Cover</span> <strong>{formatInr(policy.coverAmount)}</strong>
        </div>
        <div>
          <span>Premium</span> <strong>{formatInr(policy.premiumPaid)}</strong>
        </div>
        <div>
          <span>Period</span>{' '}
          <strong>
            {showDate(policy.startDate)} to {showDate(policy.endDate)}
          </strong>
        </div>
        <div>
          <span>Members</span>{' '}
          <strong>{policy.members.map((member) => member.fullName).join(', ')}</strong>
        </div>
      </div>
      {policy.canCancel && (
        <p className="policy-note">Free-look ends on {showDate(policy.freeLookEnd)}.</p>
      )}
      {policy.status === 'ACTIVE' && (
        <p className="policy-note">Renewal due in {policy.renewal.daysToRenewal} days.</p>
      )}
      {policy.status === 'GRACE' && (
        <p className="notice">
          In grace period until {showDate(policy.renewal.graceEnd)}. Renew to stay covered.
        </p>
      )}
      {policy.renewal.renewNowAvailable && (
        <Link className="button-link" to={`/policies/${policy.policyNo}`}>
          Renew now
        </Link>
      )}
    </article>
  )
}
