import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { label, type StaffClaim } from '../claims/types'

// Claims queue for officers and managers, oldest first as the API returns it.
export function StaffClaimsPage() {
  const queue = useQuery({
    queryKey: ['staff-claims'],
    queryFn: () => api<{ items: StaffClaim[] }>('/staff/claims'),
  })
  if (queue.isPending) return <Loader />
  if (queue.isError) return <ErrorBanner message={queue.error.message} />
  if (queue.data.items.length === 0) return <p>The claims queue is empty.</p>
  return (
    <section>
      <h1>Claims queue</h1>
      <table cellPadding={6}>
        <thead>
          <tr>
            <th>Claim</th>
            <th>Customer</th>
            <th>Plan</th>
            <th>Estimate</th>
            <th>Payable</th>
            <th>Authority</th>
            <th>Status</th>
            <th>Waiting since</th>
          </tr>
        </thead>
        <tbody>
          {queue.data.items.map((item) => (
            <tr key={item.claimNo}>
              <td>
                <Link to={`/staff/claims/${item.claimNo}`}>{item.claimNo}</Link>
              </td>
              <td>{item.customerName}</td>
              <td>{item.planName}</td>
              <td>{formatInr(item.estimate)}</td>
              <td>{item.eligibility ? formatInr(item.eligibility.payable) : '-'}</td>
              <td>{label(item.requiredAuthority)}</td>
              <td>{label(item.status)}</td>
              <td>{item.waitingSince}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
