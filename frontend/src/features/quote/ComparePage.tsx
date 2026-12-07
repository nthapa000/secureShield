import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import type { PlanItem } from './types'

// Side-by-side table of the 7 features of up to 3 selected plans; co-pay is highlighted.
export function ComparePage() {
  const [params] = useSearchParams()
  const query = params.toString()
  const compare = useQuery({
    queryKey: ['compare', query],
    queryFn: () => api<{ items: PlanItem[] }>(`/plans/compare?${query}`),
    enabled: params.get('ids') !== null,
  })
  if (params.get('ids') === null)
    return <p className="empty-state">Pick 2 or 3 plans on the plans page first.</p>
  if (compare.isLoading) return <Loader />
  if (compare.error) return <ErrorBanner message={compare.error.message} />
  const plans = compare.data!.items
  const rows: [string, (p: PlanItem) => string][] = [
    ['Premium a year', (p) => (p.annualPremium ? formatInr(p.annualPremium) : 'Not rated')],
    ['Room rent', (p) => p.features.roomRent],
    ['Co-pay', (p) => `${p.features.copayPct}%`],
    ['Waiting period (existing conditions)', (p) => `${p.features.pedWaitMonths} months`],
    ['Restoration', (p) => p.features.restoration],
    ['Maternity', (p) => p.features.maternity],
    ['Cashless hospitals', (p) => p.features.cashlessHospitals.toLocaleString('en-IN')],
    ['Claim settlement', (p) => `${p.features.claimSettlementPct}%`],
  ]
  return (
    <section>
      <div className="page-head">
        <h1>Compare plans</h1>
        <p>
          Seven key features side by side. A co-pay is highlighted because you pay part of every
          claim.
        </p>
      </div>
      <div className="table-wrap">
        <table className="compare-table">
          <thead>
            <tr>
              <th />
              {plans.map((p) => (
                <th key={p.planId}>{p.planName}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(([label, value]) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {plans.map((p) => (
                  <td
                    key={p.planId}
                    className={
                      label === 'Co-pay' && p.features.copayPct > 0 ? 'warn-cell' : undefined
                    }
                  >
                    {value(p)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
