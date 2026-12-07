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
      <p className="empty-state">
        Start with a quick quote on the <Link to="/">home page</Link>.
      </p>
    )
  return (
    <section>
      <div className="page-head">
        <h1>Plans for your family</h1>
        <p>Premiums come from one rating engine. Pick 2 or 3 plans to compare them side by side.</p>
      </div>
      <div className="toolbar">
        {FILTERS.map(([name, label]) => (
          <label key={name} className="chip">
            <input
              type="checkbox"
              checked={filters.includes(name)}
              onChange={() => toggleFilter(name)}
            />
            {label}
          </label>
        ))}
        <span className="spacer" />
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
      {plans.data?.items.length === 0 && (
        <p className="empty-state">No plans match these filters. Try removing one.</p>
      )}
      <div className="plan-grid">
        {plans.data?.items.map((plan) => (
          <article key={plan.planId} className="plan-card">
            <h2>
              {plan.planName} {plan.popular && <mark>Popular</mark>}
            </h2>
            <div className="insurer">{plan.insurer}</div>
            {plan.rated ? (
              <div className="premium">
                {formatInr(plan.annualPremium!)} <small>a year</small>
              </div>
            ) : (
              <p className="muted">
                <em>{plan.notRatedReason}</em>
              </p>
            )}
            <ul className="feature-list">
              <li>Room: {plan.features.roomRent}</li>
              <li>Co-pay: {plan.features.copayPct}%</li>
              <li>Waiting period: {plan.features.pedWaitMonths} months</li>
              <li>{plan.features.cashlessHospitals.toLocaleString('en-IN')} cashless hospitals</li>
            </ul>
            <div className="card-actions">
              <label className="chip">
                <input
                  type="checkbox"
                  checked={selected.includes(plan.planId)}
                  onChange={() => toggle(plan.planId)}
                />
                Compare
              </label>
              {plan.rated && (
                <Link
                  className="button-link"
                  to={`/quote/${plan.planId}?members=${members}&cover=${cover}`}
                >
                  See breakdown
                </Link>
              )}
            </div>
          </article>
        ))}
      </div>
      {selected.length >= 2 && (
        <div className="compare-bar">
          <Link
            className="button-link"
            to={`/compare?ids=${selected.join(',')}&members=${members}&cover=${cover}`}
          >
            Compare {selected.length} plans
          </Link>
        </div>
      )}
    </section>
  )
}
