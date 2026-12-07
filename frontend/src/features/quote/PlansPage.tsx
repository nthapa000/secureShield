import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { readSearch, type PlanItem } from './types'

const FILTERS = [
  ['no_copay', 'No co-pay'],
  ['short_wait', 'Waiting 24 months or less'],
  ['maternity', 'Maternity'],
]
const SORTS = [
  ['premium', 'Lowest premium'],
  ['wait', 'Shortest wait'],
  ['csr', 'Best claim settlement'],
]
const MAX_COMPARE = 3
const SELECTED_KEY = 'secureshield.compare'

// Plans with engine premiums, filter chips, sort, and up to 3 plans picked for comparison.
export function PlansPage() {
  const [params] = useSearchParams()
  const { members, cover } = readSearch(params)
  const [filters, setFilters] = useState<string[]>([])
  const [sort, setSort] = useState('premium')
  const [selected, setSelected] = useState<string[]>(() =>
    JSON.parse(sessionStorage.getItem(SELECTED_KEY) ?? '[]'),
  )
  const query = `members=${members}&cover=${cover}&sort=${sort}&filter=${filters.join(',')}`
  const plans = useQuery({
    queryKey: ['plans', query],
    queryFn: () => api<{ items: PlanItem[] }>(`/plans?${query}`),
    enabled: members !== '',
  })

  const toggle = (id: string) => {
    const next = selected.includes(id)
      ? selected.filter((x) => x !== id)
      : [...selected, id].slice(0, MAX_COMPARE)
    setSelected(next)
    sessionStorage.setItem(SELECTED_KEY, JSON.stringify(next))
  }
  const toggleFilter = (name: string) =>
    setFilters(filters.includes(name) ? filters.filter((f) => f !== name) : [...filters, name])

  if (members === '')
    return (
      <p>
        Start with a quick quote on the <Link to="/">home page</Link>.
      </p>
    )
  return (
    <section>
      <h1>Plans for your family</h1>
      <div>
        {FILTERS.map(([name, label]) => (
          <label key={name} style={{ marginRight: 12 }}>
            <input
              type="checkbox"
              checked={filters.includes(name)}
              onChange={() => toggleFilter(name)}
            />
            {label}
          </label>
        ))}
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort plans">
          {SORTS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {plans.isLoading && <Loader />}
      {plans.error && <ErrorBanner message={plans.error.message} />}
      {plans.data?.items.length === 0 && <p>No plans match these filters. Try removing one.</p>}
      {plans.data?.items.map((plan) => (
        <article
          key={plan.planId}
          style={{ border: '1px solid #ddd', margin: '12px 0', padding: 12 }}
        >
          <h2>
            {plan.planName} <small>{plan.insurer}</small>
            {plan.popular && <mark> Popular</mark>}
          </h2>
          {plan.rated ? (
            <strong>{formatInr(plan.annualPremium!)} a year</strong>
          ) : (
            <em>{plan.notRatedReason}</em>
          )}
          <ul>
            <li>Room: {plan.features.roomRent}</li>
            <li>Co-pay: {plan.features.copayPct}%</li>
            <li>Waiting period: {plan.features.pedWaitMonths} months</li>
            <li>{plan.features.cashlessHospitals.toLocaleString('en-IN')} cashless hospitals</li>
          </ul>
          <label>
            <input
              type="checkbox"
              checked={selected.includes(plan.planId)}
              onChange={() => toggle(plan.planId)}
            />
            Compare
          </label>{' '}
          {plan.rated && (
            <Link to={`/quote/${plan.planId}?members=${members}&cover=${cover}`}>
              See breakdown
            </Link>
          )}
        </article>
      ))}
      {selected.length >= 2 && (
        <Link to={`/compare?ids=${selected.join(',')}&members=${members}&cover=${cover}`}>
          Compare {selected.length} plans
        </Link>
      )}
    </section>
  )
}
