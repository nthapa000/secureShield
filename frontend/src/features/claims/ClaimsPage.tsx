import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { label, type Claim } from './types'

// My claims: one row per claim with its status and a link to the tracker.
export function ClaimsPage() {
  const claims = useQuery({
    queryKey: ['claims'],
    queryFn: () => api<{ items: Claim[] }>('/claims'),
  })
  if (claims.isPending) return <Loader />
  if (claims.isError) return <ErrorBanner message={claims.error.message} />
  return (
    <section>
      <div className="page-head card-head">
        <div>
          <h1>My claims</h1>
          <p>Track each claim and upload the documents it still needs.</p>
        </div>
        <Link className="button-link" to="/claims/new">
          Raise a new claim
        </Link>
      </div>
      {claims.data.items.length === 0 && <p className="empty-state">You have no claims yet.</p>}
      {claims.data.items.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th>Claim</th>
              <th>Hospital</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {claims.data.items.map((claim) => (
              <tr key={claim.claimNo}>
                <td>
                  <strong>{claim.claimNo}</strong>
                </td>
                <td>{claim.hospital ?? '-'}</td>
                <td>
                  <span className={`badge s-${claim.status}`}>{label(claim.status)}</span>
                </td>
                <td className="num">
                  <Link className="open-link" to={`/claims/${claim.claimNo}`}>
                    Track
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
