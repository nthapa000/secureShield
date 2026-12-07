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
      <button onClick={() => window.print()}>Print</button>
      <h1>Policy schedule</h1>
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
              <th style={{ textAlign: 'left', paddingRight: 16 }}>{label}</th>
              <td>{value}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2>Health cards</h2>
      {data.members.map((member) => (
        <div
          key={member.fullName}
          style={{ border: '1px solid #333', borderRadius: 8, padding: 12, width: 320, margin: 8 }}
        >
          <strong>SecureShield health card (demo)</strong>
          <div>{member.fullName}</div>
          <div>
            {data.planName} · {data.policyNo}
          </div>
          <div>
            Valid {showDate(data.startDate)} to {showDate(data.endDate)}
          </div>
        </div>
      ))}
    </section>
  )
}
