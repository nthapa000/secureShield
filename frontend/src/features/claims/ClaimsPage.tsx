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
      <h1>My claims</h1>
      <p>
        <Link to="/claims/new">Raise a new claim</Link>
      </p>
      {claims.data.items.length === 0 && <p>You have no claims yet.</p>}
      <ul>
        {claims.data.items.map((claim) => (
          <li key={claim.claimNo}>
            <Link to={`/claims/${claim.claimNo}`}>{claim.claimNo}</Link> · {label(claim.status)}
            {claim.hospital && ` · ${claim.hospital}`}
          </li>
        ))}
      </ul>
    </section>
  )
}
