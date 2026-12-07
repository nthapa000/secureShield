import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { showDate, type CancelResult, type Policy } from '../proposal/types'

// Policy detail: facts, members, nominee; free-look cancel and renewal.
export function PolicyDetailPage() {
  const { policyNo = '' } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const policy = useQuery({
    queryKey: ['policy', policyNo],
    queryFn: () => api<Policy>(`/policies/${policyNo}`),
  })
  const cancel = useMutation({
    mutationFn: () =>
      api<CancelResult>(`/policies/${policyNo}/cancel`, { method: 'POST', body: '{}' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['policy', policyNo] })
      queryClient.invalidateQueries({ queryKey: ['policies'] })
    },
  })
  const renew = useMutation({
    mutationFn: () =>
      api<{ quoteRef: string }>(`/policies/${policyNo}/renewal-quote`, { method: 'POST' }),
    onSuccess: (quote) => navigate(`/proposal/${quote.quoteRef}`),
  })

  if (policy.isPending) return <Loader />
  if (policy.isError) return <ErrorBanner message={policy.error.message} />
  const data = policy.data
  const confirmCancel = () => {
    if (
      window.confirm('Cancel this policy? The refund is the premium less the days of cover used.')
    )
      cancel.mutate()
  }
  return (
    <section>
      <h1>
        {data.planName} <small>{data.policyNo}</small>
      </h1>
      <p>
        <strong>{data.statusLabel}</strong> · {data.insurer} · Cover {formatInr(data.coverAmount)} ·
        Premium paid {formatInr(data.premiumPaid)}
      </p>
      <p>
        Period {showDate(data.startDate)} to {showDate(data.endDate)} · Covered since{' '}
        {showDate(data.coverSince)} · Policy wording version {data.wordingVersion}
      </p>
      <h2>Members</h2>
      <ul>
        {data.members.map((member) => (
          <li key={member.fullName}>
            {member.fullName} ({member.relation})
          </li>
        ))}
      </ul>
      {data.nominee && (
        <p>
          Nominee: {data.nominee.name} ({data.nominee.relationship}, {data.nominee.sharePct}%)
        </p>
      )}
      <p>
        Renewal: {data.renewal.daysToRenewal} days left · reminder{' '}
        {showDate(data.renewal.reminderDate)} · grace until {showDate(data.renewal.graceEnd)}
      </p>
      {data.renewal.renewNowAvailable && (
        <button onClick={() => renew.mutate()} disabled={renew.isPending}>
          Renew now
        </button>
      )}
      {data.canCancel && (
        <button onClick={confirmCancel} disabled={cancel.isPending} style={{ marginLeft: 8 }}>
          Cancel (free-look until {showDate(data.freeLookEnd)})
        </button>
      )}
      {cancel.data && (
        <p role="status">
          Cancelled on {showDate(cancel.data.cancelledOn)}. Refund {formatInr(cancel.data.refund)} (
          {cancel.data.refundReason})
        </p>
      )}
      {cancel.isError && <ErrorBanner message={cancel.error.message} />}
      {renew.isError && <ErrorBanner message={renew.error.message} />}
      <p>
        <Link to={`/policies/${data.policyNo}/print`}>Printable policy and health cards</Link>
      </p>
    </section>
  )
}
