import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api } from '../../app/api'
import { useAuth } from '../../app/auth'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { ADDONS, COVERS, membersBody, readSearch, type Breakdown, type SavedQuote } from './types'

// Premium breakdown with add-on toggles and a cover selector; Buy saves the quote.
export function QuotePage() {
  const { planId } = useParams()
  const [params, setParams] = useSearchParams()
  const { members, cover } = readSearch(params)
  const [addons, setAddons] = useState<string[]>([])
  const { user } = useAuth()
  const navigate = useNavigate()
  const body = { planId, coverAmount: cover, members: membersBody(members), addons }

  const preview = useQuery({
    queryKey: ['preview', planId, cover, members, addons],
    queryFn: () =>
      api<Breakdown>('/quotes/preview', { method: 'POST', body: JSON.stringify(body) }),
  })
  const save = useMutation({
    mutationFn: () => api<SavedQuote>('/quotes', { method: 'POST', body: JSON.stringify(body) }),
    onSuccess: (quote) => navigate(`/proposal/${quote.quoteRef}`),
  })

  const buy = () =>
    user
      ? save.mutate()
      : navigate(`/login?next=${encodeURIComponent(location.pathname + location.search)}`)
  const toggle = (code: string) =>
    setAddons(addons.includes(code) ? addons.filter((c) => c !== code) : [...addons, code])
  const b = preview.data
  return (
    <section>
      <div className="page-head">
        <h1>Premium breakdown</h1>
        <p>Change the cover or add-ons to see the price update. Nothing is hidden.</p>
      </div>
      <div className="toolbar">
        <select
          value={cover}
          aria-label="Cover amount"
          onChange={(e) => setParams({ members, cover: e.target.value })}
        >
          {COVERS.map((c) => (
            <option key={c} value={c}>
              {formatInr(c)}
            </option>
          ))}
        </select>
        {ADDONS.map((a) => (
          <label key={a.code} className="chip">
            <input
              type="checkbox"
              checked={addons.includes(a.code)}
              onChange={() => toggle(a.code)}
            />
            {a.label}
          </label>
        ))}
      </div>
      {preview.isLoading && <Loader />}
      {preview.error && <ErrorBanner message={preview.error.message} />}
      {b && (
        <div className="table-wrap">
          <table className="breakdown">
            <tbody>
              <tr>
                <th>Base premium</th>
                <td>{formatInr(b.basePremium)}</td>
              </tr>
              <tr>
                <th>Family factor ({b.familyType})</th>
                <td>x {b.familyFactor}</td>
              </tr>
              <tr>
                <th>Age factor (eldest {b.eldestAge})</th>
                <td>x {b.ageFactor}</td>
              </tr>
              <tr>
                <th>Plan premium</th>
                <td>{formatInr(b.planPremium)}</td>
              </tr>
              <tr>
                <th>Online discount ({b.discountPct}%)</th>
                <td>- {formatInr(b.discount)}</td>
              </tr>
              {b.addons.map((a) => (
                <tr key={a.code}>
                  <th>{a.name}</th>
                  <td>+ {formatInr(a.price)}</td>
                </tr>
              ))}
              <tr>
                <th>Taxes ({b.taxRatePct}%)</th>
                <td>{formatInr(b.taxes)}</td>
              </tr>
              <tr className="total-row">
                <th>Total payable</th>
                <td>
                  <strong>{formatInr(b.totalPayable)}</strong> (about{' '}
                  {formatInr(b.monthlyEquivalent)} a month)
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
      {save.error && <ErrorBanner message={save.error.message} />}
      <div className="form-actions">
        <button onClick={buy} disabled={!b || save.isPending}>
          Buy this plan
        </button>
      </div>
    </section>
  )
}
