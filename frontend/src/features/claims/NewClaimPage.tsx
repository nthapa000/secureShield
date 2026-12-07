import { useMutation, useQuery } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import type { Policy } from '../proposal/types'
import type { Claim } from './types'

// Raise a claim: pick one of my policies and give the admission facts.
export function NewClaimPage() {
  const navigate = useNavigate()
  const [policyNo, setPolicyNo] = useState('')
  const [memberName, setMemberName] = useState('')
  const [hospital, setHospital] = useState('')
  const [admissionDate, setAdmissionDate] = useState('')
  const [cause, setCause] = useState('ILLNESS')
  const [mode, setMode] = useState('CASHLESS')
  const [estimate, setEstimate] = useState('')
  const [consumables, setConsumables] = useState('0')
  const policies = useQuery({
    queryKey: ['policies'],
    queryFn: () => api<{ items: Policy[] }>('/policies'),
  })
  const raise = useMutation({
    mutationFn: (body: object) =>
      api<Claim>('/claims', { method: 'POST', body: JSON.stringify(body) }),
    onSuccess: (claim) => navigate(`/claims/${claim.claimNo}`),
  })

  if (policies.isPending) return <Loader />
  if (policies.isError) return <ErrorBanner message={policies.error.message} />
  if (policies.data.items.length === 0)
    return <p className="empty-state">You need a policy before raising a claim.</p>
  const selected = policies.data.items.find((policy) => policy.policyNo === policyNo)

  // Send the claim with whole-rupee amounts.
  const submit = (event: FormEvent) => {
    event.preventDefault()
    raise.mutate({
      policyNo,
      memberName,
      hospital,
      admissionDate,
      mode,
      cause,
      relatedToDeclaredCondition: false,
      estimate: Number(estimate),
      consumables: Number(consumables),
    })
  }
  return (
    <section>
      <div className="page-head">
        <h1>Raise a claim</h1>
        <p>Pick the policy and member, then give the admission details.</p>
      </div>
      <form onSubmit={submit} className="form-narrow">
        <label>
          Policy{' '}
          <select value={policyNo} onChange={(e) => setPolicyNo(e.target.value)} required>
            <option value="">Choose a policy</option>
            {policies.data.items.map((policy) => (
              <option key={policy.policyNo} value={policy.policyNo}>
                {policy.planName} · {policy.policyNo} ({policy.statusLabel})
              </option>
            ))}
          </select>
        </label>
        <label>
          Member{' '}
          <select value={memberName} onChange={(e) => setMemberName(e.target.value)} required>
            <option value="">Choose a member</option>
            {selected?.members.map((member) => (
              <option key={member.fullName} value={member.fullName}>
                {member.fullName} ({member.relation})
              </option>
            ))}
          </select>
        </label>
        <label>
          Hospital <input value={hospital} onChange={(e) => setHospital(e.target.value)} required />
        </label>
        <label>
          Admission date{' '}
          <input
            type="date"
            value={admissionDate}
            onChange={(e) => setAdmissionDate(e.target.value)}
            required
          />
        </label>
        <label>
          Cause{' '}
          <select value={cause} onChange={(e) => setCause(e.target.value)}>
            <option value="ILLNESS">Illness</option>
            <option value="ACCIDENT">Accident</option>
          </select>
        </label>
        <label>
          Mode{' '}
          <select value={mode} onChange={(e) => setMode(e.target.value)}>
            <option value="CASHLESS">Cashless</option>
            <option value="REIMBURSEMENT">Reimbursement</option>
          </select>
        </label>
        <label>
          Estimate (Rs){' '}
          <input
            type="number"
            min={1}
            step={1}
            value={estimate}
            onChange={(e) => setEstimate(e.target.value)}
            required
          />
        </label>
        <label>
          Consumables (Rs){' '}
          <input
            type="number"
            min={0}
            step={1}
            value={consumables}
            onChange={(e) => setConsumables(e.target.value)}
          />
        </label>
        <div className="form-actions">
          <button type="submit" disabled={raise.isPending}>
            Raise claim
          </button>
        </div>
      </form>
      {raise.isError && <ErrorBanner message={raise.error.message} />}
    </section>
  )
}
