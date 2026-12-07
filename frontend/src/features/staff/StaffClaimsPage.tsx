import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { label, type StaffClaim } from '../claims/types'

// Page title and one-line description shared by every state of the queue.
function QueueHeader() {
  return (
    <div className="page-head">
      <h1>Claims queue</h1>
      <p>Claims waiting for review, oldest first. Open a claim to check eligibility and decide.</p>
    </div>
  )
}

// Claims queue for officers and managers, oldest first as the API returns it.
export function StaffClaimsPage() {
  const queue = useQuery({
    queryKey: ['staff-claims'],
    queryFn: () => api<{ items: StaffClaim[] }>('/staff/claims'),
  })
  if (queue.isPending) return <Loader />
  if (queue.isError) return <ErrorBanner message={queue.error.message} />
  if (queue.data.items.length === 0)
    return (
      <section>
        <QueueHeader />
        <p className="empty-state">The claims queue is empty.</p>
      </section>
    )
  return (
    <section>
      <QueueHeader />
      <table className="data-table">
        <thead>
          <tr>
            <th>Claim</th>
            <th>Customer</th>
            <th>Plan</th>
            <th className="num">Estimate</th>
            <th className="num">Payable</th>
            <th>Authority</th>
            <th>Status</th>
            <th>Waiting since</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {queue.data.items.map((item) => (
            <tr key={item.claimNo}>
              <td>
                <strong>{item.claimNo}</strong>
              </td>
              <td>{item.customerName}</td>
              <td>{item.planName}</td>
              <td className="num">{formatInr(item.estimate)}</td>
              <td className="num">
                {item.eligibility ? formatInr(item.eligibility.payable) : '-'}
              </td>
              <td>
                <span
                  className={`badge ${item.requiredAuthority === 'SENIOR_CLAIMS_MANAGER' ? 'purple' : ''}`}
                >
                  {label(item.requiredAuthority)}
                </span>
              </td>
              <td>
                <span className={`badge s-${item.status}`}>{label(item.status)}</span>
              </td>
              <td className="muted">{item.waitingSince}</td>
              <td>
                <Link className="open-link" to={`/staff/claims/${item.claimNo}`}>
                  Open
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
