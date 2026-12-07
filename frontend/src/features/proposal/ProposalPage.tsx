import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'
import { api, ApiError } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { formatInr } from '../../app/money'
import { relationsFor, type Proposal, type SavedQuote } from './types'

const CONDITIONS = [
  'HYPERTENSION',
  'DIABETES',
  'ASTHMA',
  'THYROID',
  'CANCER',
  'HEART_DISEASE',
  'KIDNEY_DISEASE',
  'HIV',
  'OTHER',
]
const NAME = z.string().regex(/^[A-Za-z][A-Za-z .'-]{1,79}$/, 'Use letters only for names')

// Mirrors the API rules (MAIN_PLAN 9.2): names, dob, one 100% nominee, PIN, both ticks.
const proposalSchema = z.object({
  members: z.array(
    z.object({
      relation: z.string(),
      fullName: NAME,
      dob: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Enter a date of birth'),
      condition: z
        .object({ code: z.string(), details: z.string().max(300), sinceYear: z.number().int() })
        .nullable(),
    }),
  ),
  nominee: z.object({ name: NAME, relationship: z.string(), sharePct: z.literal(100) }),
  address: z.object({
    line1: z.string().min(3, 'Enter your address'),
    city: z.string().min(2, 'Enter your city'),
    pinCode: z.string().regex(/^[1-9][0-9]{5}$/, 'PIN code is 6 digits'),
  }),
  declarations: z.object({ infoTrue: z.literal(true), wordingRead: z.literal(true) }),
})
type ProposalForm = z.infer<typeof proposalSchema>
// While editing, the ticks can be false; the schema only lets true through.
type FormState = Omit<ProposalForm, 'declarations'> & {
  declarations: { infoTrue: boolean; wordingRead: boolean }
}
type MemberForm = ProposalForm['members'][number]

// Proposal: members, conditions, nominee, address, ticks; then the underwriting result.
export function ProposalPage() {
  const { quoteRef = '' } = useParams()
  const quote = useQuery({
    queryKey: ['quote', quoteRef],
    queryFn: () => api<SavedQuote>(`/quotes/${quoteRef}`),
  })
  if (quote.isPending) return <Loader />
  if (quote.isError) return <ErrorBanner message={quote.error.message} />
  if (quote.data.expired)
    return <ErrorBanner message="This quote has expired. Please get a new quote." />
  return <ProposalFormView quote={quote.data} />
}

// The form itself, once the quote is loaded.
function ProposalFormView({ quote }: { quote: SavedQuote }) {
  const navigate = useNavigate()
  const [form, setForm] = useState<FormState>(() => emptyForm(quote))
  const [problems, setProblems] = useState<string[]>([])
  const submit = useMutation({
    mutationFn: (body: ProposalForm) =>
      api<Proposal>('/proposals', {
        method: 'POST',
        body: JSON.stringify({ quoteRef: quote.quoteRef, ...body, renewalOfPolicyNo: null }),
      }),
  })
  const setMember = (index: number, member: MemberForm) =>
    setForm({ ...form, members: form.members.map((m, i) => (i === index ? member : m)) })

  const onSubmit = (event: React.FormEvent) => {
    event.preventDefault()
    const parsed = proposalSchema.safeParse(form)
    if (!parsed.success) return setProblems(parsed.error.issues.map((issue) => issue.message))
    setProblems([])
    submit.mutate(parsed.data)
  }

  if (submit.data) return <UnderwritingPanel proposal={submit.data} onPay={navigate} />
  return (
    <form onSubmit={onSubmit}>
      <div className="page-head">
        <h1>Proposal</h1>
        <p>Tell us about each member, a nominee and your address. Then we check the proposal.</p>
      </div>
      <div className="summary-strip">
        <div>
          <span>Quote</span>
          <strong>{quote.quoteRef}</strong>
        </div>
        <div>
          <span>Plan</span>
          <strong>{quote.planId}</strong>
        </div>
        <div>
          <span>Cover</span>
          <strong>{formatInr(quote.coverAmount)}</strong>
        </div>
        <div>
          <span>Total</span>
          <strong>{formatInr(quote.totalPayable)}</strong>
        </div>
      </div>
      {form.members.map((member, index) => (
        <MemberFields key={index} member={member} onChange={(m) => setMember(index, m)} />
      ))}
      <fieldset>
        <legend>Nominee (100%)</legend>
        <div className="field-row">
          <input
            aria-label="Nominee name"
            value={form.nominee.name}
            onChange={(e) =>
              setForm({ ...form, nominee: { ...form.nominee, name: e.target.value } })
            }
          />
          <select
            aria-label="Nominee relationship"
            value={form.nominee.relationship}
            onChange={(e) =>
              setForm({ ...form, nominee: { ...form.nominee, relationship: e.target.value } })
            }
          >
            {['SPOUSE', 'SON', 'DAUGHTER', 'FATHER', 'MOTHER', 'SIBLING', 'OTHER'].map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
        </div>
      </fieldset>
      <fieldset>
        <legend>Address</legend>
        <div className="field-row">
          {(['line1', 'city', 'pinCode'] as const).map((field) => (
            <input
              key={field}
              aria-label={field}
              placeholder={field}
              value={form.address[field]}
              onChange={(e) =>
                setForm({ ...form, address: { ...form.address, [field]: e.target.value } })
              }
            />
          ))}
        </div>
      </fieldset>
      <div className="declarations">
        <label>
          <input
            type="checkbox"
            checked={form.declarations.infoTrue}
            onChange={(e) =>
              setForm({
                ...form,
                declarations: { ...form.declarations, infoTrue: e.target.checked },
              })
            }
          />
          The information I gave is true and complete.
        </label>
        <label>
          <input
            type="checkbox"
            checked={form.declarations.wordingRead}
            onChange={(e) =>
              setForm({
                ...form,
                declarations: { ...form.declarations, wordingRead: e.target.checked },
              })
            }
          />
          I have read the policy wording, including exclusions and waiting periods.
        </label>
      </div>
      {problems.map((problem) => (
        <ErrorBanner key={problem} message={problem} />
      ))}
      {submit.isError && <ErrorBanner message={errorText(submit.error)} />}
      <div className="form-actions">
        <button type="submit" disabled={submit.isPending}>
          Submit proposal
        </button>
      </div>
    </form>
  )
}

// One member's name, dob and optional condition.
function MemberFields({
  member,
  onChange,
}: {
  member: MemberForm
  onChange: (m: MemberForm) => void
}) {
  const condition = member.condition
  return (
    <fieldset>
      <legend>{member.relation}</legend>
      <div className="field-row">
        {member.relation !== 'self' && member.relation !== 'spouse' && (
          <select
            aria-label="Child relation"
            value={member.relation}
            onChange={(e) => onChange({ ...member, relation: e.target.value })}
          >
            <option value="son">son</option>
            <option value="daughter">daughter</option>
          </select>
        )}
        <input
          aria-label="Full name"
          placeholder="Full name"
          value={member.fullName}
          onChange={(e) => onChange({ ...member, fullName: e.target.value })}
        />
        <input
          aria-label="Date of birth"
          type="date"
          value={member.dob}
          onChange={(e) => onChange({ ...member, dob: e.target.value })}
        />
      </div>
      <label>
        <input
          type="checkbox"
          checked={condition !== null}
          onChange={(e) =>
            onChange({
              ...member,
              condition: e.target.checked
                ? { code: 'HYPERTENSION', details: '', sinceYear: new Date().getFullYear() }
                : null,
            })
          }
        />
        Has a health condition
      </label>
      {condition && (
        <div className="field-row">
          <select
            aria-label="Condition"
            value={condition.code}
            onChange={(e) =>
              onChange({ ...member, condition: { ...condition, code: e.target.value } })
            }
          >
            {CONDITIONS.map((code) => (
              <option key={code}>{code}</option>
            ))}
          </select>
          <input
            aria-label="Since year"
            type="number"
            value={condition.sinceYear}
            onChange={(e) =>
              onChange({
                ...member,
                condition: { ...condition, sinceYear: Number(e.target.value) },
              })
            }
          />
          <input
            aria-label="Details"
            placeholder="Details"
            value={condition.details}
            onChange={(e) =>
              onChange({ ...member, condition: { ...condition, details: e.target.value } })
            }
          />
        </div>
      )}
    </fieldset>
  )
}

// Underwriting result shown before payment; "Go to payment" only when it can pay.
function UnderwritingPanel({
  proposal,
  onPay,
}: {
  proposal: Proposal
  onPay: (to: string) => void
}) {
  return (
    <section>
      <div className="page-head">
        <h1>
          Underwriting result{' '}
          <span className={`badge s-${proposal.status}`}>{proposal.status}</span>
        </h1>
      </div>
      <ul className="reason-list">
        {proposal.reasons.map((reason) => (
          <li key={reason.rule + reason.member}>{reason.message}</li>
        ))}
      </ul>
      <details>
        <summary>All checks</summary>
        <ul className="check-list">
          {proposal.checks.map((check) => (
            <li key={check.rule + check.message} className={check.passed ? 'pass' : 'fail'}>
              {check.passed ? 'Passed' : 'Not passed'}: {check.message}
            </li>
          ))}
        </ul>
      </details>
      {proposal.canPay ? (
        <button onClick={() => onPay(`/payment/${proposal.proposalId}`)}>
          Go to payment ({formatInr(proposal.totalPayable)})
        </button>
      ) : (
        <p className="notice">
          This proposal cannot be paid online. An underwriter may contact you.
        </p>
      )}
    </section>
  )
}

// Plain message for the proposal error codes.
function errorText(error: Error): string {
  if (error instanceof ApiError && error.code === 'PRICE_CHANGED')
    return `${error.message} New total: ${formatInr(Number(error.details.newTotal))}.`
  return error.message
}

// Start the form with one row per member the quote was priced for.
function emptyForm(quote: SavedQuote): FormState {
  return {
    members: relationsFor(quote.familyType).map((relation) => ({
      relation,
      fullName: '',
      dob: '',
      condition: null,
    })),
    nominee: { name: '', relationship: 'SPOUSE', sharePct: 100 },
    address: { line1: '', city: '', pinCode: '' },
    declarations: { infoTrue: false, wordingRead: false },
  }
}
