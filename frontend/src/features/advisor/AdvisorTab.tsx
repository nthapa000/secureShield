import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'

const MAX_CHARS = 1000 // brief: AI-A input cap (server returns 413 above it)

interface Recommendation {
  planId: string
  insurer: string
  planName: string
  annualPremium: number
  reason: string
  withinBudget: boolean
  aboveBudgetBy: number
  flags: string[]
}

interface AdvisorResponse {
  mode: string
  interpretedRequirement: string | null
  members: number[]
  coverAmount: number | null
  recommendations: Recommendation[]
  excludedPlans: { planId: string; planName: string; why: string }[]
  clarifyingQuestion: string | null
  message: string | null
  notes: string[]
  disclaimer: string
  fallback: { reason: string; compareUrl: string } | null
}

// Plan advisor: free text in, ranked plans with engine premiums out (AI-A, MAIN_PLAN 12a.3).
export function AdvisorTab() {
  const [message, setMessage] = useState('')
  const advise = useMutation({
    mutationFn: (text: string) =>
      api<AdvisorResponse>('/ai/advisor', {
        method: 'POST',
        body: JSON.stringify({ message: text }),
      }),
  })

  return (
    <section aria-label="Plan advisor">
      <form
        onSubmit={(event) => {
          event.preventDefault()
          if (message.trim()) advise.mutate(message.trim())
        }}
      >
        <label htmlFor="advisor-message">Tell us who to cover, ages, city, cover and budget</label>
        <textarea
          id="advisor-message"
          rows={4}
          maxLength={MAX_CHARS}
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          placeholder="I'm 35, wife 33, son 6, Pune, 10 lakh, under 25,000, short waiting period"
        />
        <small>
          {message.length}/{MAX_CHARS}
        </small>
        <div>
          <button type="submit" disabled={advise.isPending || !message.trim()}>
            Get advice
          </button>
        </div>
      </form>
      {advise.isPending && <Loader />}
      {advise.isError && (
        <ErrorBanner
          message={advise.error instanceof ApiError ? advise.error.message : 'Please try again.'}
        />
      )}
      {advise.data && <AdvisorResult result={advise.data} />}
    </section>
  )
}

// One advisor answer: restated need, cards, left-out list, question, notes and disclaimer.
function AdvisorResult({ result }: { result: AdvisorResponse }) {
  if (result.mode === 'FALLBACK') {
    return (
      <div role="status" className="ai-answer">
        <p>{result.message}</p>
        <Link className="button-link" to={result.fallback?.compareUrl ?? '/plans'}>
          Compare plans
        </Link>
        <small className="disclaimer">{result.disclaimer}</small>
      </div>
    )
  }
  return (
    <div>
      {result.interpretedRequirement && (
        <p className="ai-answer">
          <strong>You asked for:</strong> {result.interpretedRequirement}
        </p>
      )}
      {result.message && <p>{result.message}</p>}
      {result.clarifyingQuestion && (
        <p>
          <strong>{result.clarifyingQuestion}</strong>
        </p>
      )}
      {result.recommendations.map((plan, index) => (
        <PlanCard key={plan.planId} plan={plan} rank={index + 1} />
      ))}
      {result.excludedPlans.length > 0 && (
        <details>
          <summary>Plans left out</summary>
          <ul>
            {result.excludedPlans.map((plan) => (
              <li key={plan.planId}>
                {plan.planName}: {plan.why}
              </li>
            ))}
          </ul>
        </details>
      )}
      {result.notes.map((note) => (
        <p key={note}>
          <em>{note}</em>
        </p>
      ))}
      <small className="disclaimer">{result.disclaimer}</small>
    </div>
  )
}

// A ranked plan card; the premium is the engine's, shown only through formatInr.
function PlanCard({ plan, rank }: { plan: Recommendation; rank: number }) {
  return (
    <article className="ai-plan-card">
      <h3>
        {rank}. {plan.planName} <small>({plan.insurer})</small>
      </h3>
      <div className="premium">
        {formatInr(plan.annualPremium)} <small>a year</small>
      </div>
      {!plan.withinBudget && (
        <div className="over-budget">Above budget by {formatInr(plan.aboveBudgetBy)}</div>
      )}
      <p className="policy-note">{plan.reason}</p>
    </article>
  )
}
