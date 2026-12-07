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
      <div className="page-head card-head">
        <div>
          <h1>{data.planName}</h1>
          <p>
            {data.insurer} · {data.policyNo}
          </p>
        </div>
        <span className={`badge s-${data.status}`}>{data.statusLabel}</span>
      </div>
      <div className="two-col">
        <div className="card">
          <h3>Policy</h3>
          <dl className="facts">
            <dt>Cover</dt>
            <dd>{formatInr(data.coverAmount)}</dd>
            <dt>Premium paid</dt>
            <dd>{formatInr(data.premiumPaid)}</dd>
            <dt>Period</dt>
            <dd>
              {showDate(data.startDate)} to {showDate(data.endDate)}
            </dd>
            <dt>Covered since</dt>
            <dd>{showDate(data.coverSince)}</dd>
            <dt>Policy wording</dt>
            <dd>version {data.wordingVersion}</dd>
          </dl>
        </div>
        <div className="card">
          <h3>Members</h3>
          <ul className="doc-list">
            {data.members.map((member) => (
              <li key={member.fullName}>
                {member.fullName} <span className="muted">{member.relation}</span>
              </li>
            ))}
          </ul>
          {data.nominee && (
            <p className="policy-note">
              Nominee: {data.nominee.name} ({data.nominee.relationship}, {data.nominee.sharePct}%)
            </p>
          )}
        </div>
      </div>
      <div className="card">
        <h3>Renewal and cancellation</h3>
        <p className="policy-note">
          {data.renewal.daysToRenewal} days left · reminder {showDate(data.renewal.reminderDate)} ·
          grace until {showDate(data.renewal.graceEnd)}
        </p>
        <div className="form-actions">
          {data.renewal.renewNowAvailable && (
            <button onClick={() => renew.mutate()} disabled={renew.isPending}>
              Renew now
            </button>
          )}
          {data.canCancel && (
            <button className="danger" onClick={confirmCancel} disabled={cancel.isPending}>
              Cancel (free-look until {showDate(data.freeLookEnd)})
            </button>
          )}
        </div>
      </div>
      {cancel.data && (
        <p role="status" className="success-note">
          Cancelled on {showDate(cancel.data.cancelledOn)}. Refund {formatInr(cancel.data.refund)} (
          {cancel.data.refundReason})
        </p>
      )}
      {cancel.isError && <ErrorBanner message={cancel.error.message} />}
      {renew.isError && <ErrorBanner message={renew.error.message} />}
      <p>
        <Link className="button-link secondary" to={`/policies/${data.policyNo}/print`}>
          Printable policy and health cards
        </Link>
      </p>
    </section>
  )
}
