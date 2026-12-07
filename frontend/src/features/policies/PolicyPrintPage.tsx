import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { showDate, type Policy } from '../proposal/types'

// Print-friendly policy schedule plus one health card per member.
export function PolicyPrintPage() {
  const { policyNo = '' } = useParams()
  const policy = useQuery({
    queryKey: ['policy', policyNo],
    queryFn: () => api<Policy>(`/policies/${policyNo}`),
  })
  if (policy.isPending) return <Loader />
  if (policy.isError) return <ErrorBanner message={policy.error.message} />
  const data = policy.data
  return (
    <section>
      <div className="page-head card-head">
        <h1>Policy schedule</h1>
        <button className="no-print" onClick={() => window.print()}>
          Print
        </button>
      </div>
      <div className="table-wrap">
        <table>
          <tbody>
            {[
              ['Policy number', data.policyNo],
              ['Plan', `${data.planName} (${data.insurer})`],
              ['Sum insured', formatInr(data.coverAmount)],
              ['Period', `${showDate(data.startDate)} to ${showDate(data.endDate)}`],
              ['Covered since', showDate(data.coverSince)],
              ['Premium paid', formatInr(data.premiumPaid)],
              ['Policy wording version', data.wordingVersion],
              ['Status', data.statusLabel],
            ].map(([label, value]) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                <td>{value}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Health cards</h2>
      <div className="health-cards">
        {data.members.map((member) => (
          <div key={member.fullName} className="health-card">
            <strong>SecureShield health card (demo)</strong>
            <div className="holder">{member.fullName}</div>
            <div>
              {data.planName} · {data.policyNo}
            </div>
            <div>
              Valid {showDate(data.startDate)} to {showDate(data.endDate)}
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}
