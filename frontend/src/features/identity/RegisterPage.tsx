import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { api, ApiError } from '../../app/api'
import { useAuth, type User } from '../../app/auth'
import { ErrorBanner } from '../../app/ErrorBanner'

// Same rules as the API (MAIN_PLAN 9.2) so mistakes show inline before the request is sent.
const schema = z.object({
  fullName: z.string().min(2, 'Full name is required'),
  dob: z.string().regex(/^\d{4}-\d{2}-\d{2}$/, 'Use YYYY-MM-DD'),
  mobile: z.string().regex(/^[6-9][0-9]{9}$/, 'Mobile must be 10 digits starting 6 to 9'),
  email: z.string().regex(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, 'Enter a valid email'),
  pan: z
    .string()
    .regex(/^[A-Za-z]{5}[0-9]{4}[A-Za-z]$/, 'PAN is 5 letters, 4 digits, 1 letter (ABCDE1234F)'),
  pinCode: z.string().regex(/^[1-9][0-9]{5}$/, 'PIN code must be 6 digits'),
  password: z
    .string()
    .regex(
      /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$/,
      '8+ characters with upper, lower, digit and symbol',
    ),
  consentTerms: z.literal(true, { error: 'Please accept the terms' }),
  consentKyc: z.literal(true, { error: 'Please consent to the KYC check' }),
})
const FIELDS = ['fullName', 'dob', 'mobile', 'email', 'pan', 'pinCode', 'password'] as const
// Friendly label shown above each field (display only; the field names sent stay the same).
const FIELD_LABELS: Record<(typeof FIELDS)[number], string> = {
  fullName: 'Full name',
  dob: 'Date of birth (YYYY-MM-DD)',
  mobile: 'Mobile',
  email: 'Email',
  pan: 'PAN',
  pinCode: 'PIN code',
  password: 'Password',
}

// Register, then run the simulated KYC and show its status.
export function RegisterPage() {
  const [values, setValues] = useState<Record<string, string>>({})
  const [consents, setConsents] = useState({ consentTerms: false, consentKyc: false })
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [serverError, setServerError] = useState('')
  const [kyc, setKyc] = useState('')
  const { signIn } = useAuth()
  const navigate = useNavigate()

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    const body = { ...values, ...consents }
    const result = schema.safeParse(body)
    if (!result.success) {
      return setErrors(
        Object.fromEntries(result.error.issues.map((i) => [String(i.path[0]), i.message])),
      )
    }
    setErrors({})
    try {
      const { user, accessToken } = await api<{ user: User; accessToken: string }>(
        '/auth/register',
        {
          method: 'POST',
          body: JSON.stringify(body),
        },
      )
      signIn(user, accessToken)
      const verified = await api<{ kycStatus: string }>('/kyc/verify', { method: 'POST' })
      setKyc(verified.kycStatus)
    } catch (error) {
      if (error instanceof ApiError && error.details.fields) {
        const fields = error.details.fields as { field: string; message: string }[]
        setErrors(Object.fromEntries(fields.map((f) => [f.field, f.message])))
      } else setServerError((error as Error).message)
    }
  }

  if (kyc) {
    return (
      <section className="result-card ok">
        <span className="result-icon" aria-hidden="true">
          &#10003;
        </span>
        <h1>You are registered</h1>
        <p>
          KYC status: <strong>{kyc}</strong>. Your PAN is stored encrypted and shown masked.
        </p>
        <button onClick={() => navigate('/plans')}>Choose a plan</button>{' '}
        <Link className="button-link secondary" to="/">
          Get a quote
        </Link>
      </section>
    )
  }
  return (
    <form className="auth-form" onSubmit={submit}>
      <h1>Create your account</h1>
      <p className="lead">Step 1 of 3: Account and KYC. Then choose a plan, then buy.</p>
      {FIELDS.map((name) => (
        <div key={name}>
          <label>
            {FIELD_LABELS[name]}{' '}
            <input
              type={name === 'password' ? 'password' : 'text'}
              value={values[name] ?? ''}
              onChange={(e) => setValues({ ...values, [name]: e.target.value })}
            />
          </label>
          {errors[name] && (
            <span role="alert" className="field-error">
              {errors[name]}
            </span>
          )}
        </div>
      ))}
      {(['consentTerms', 'consentKyc'] as const).map((name) => (
        <div key={name}>
          <label>
            <input
              type="checkbox"
              checked={consents[name]}
              onChange={(e) => setConsents({ ...consents, [name]: e.target.checked })}
            />
            {name === 'consentTerms' ? 'I accept the terms' : 'I consent to the KYC check'}
          </label>
          {errors[name] && (
            <span role="alert" className="field-error">
              {errors[name]}
            </span>
          )}
        </div>
      ))}
      {serverError && <ErrorBanner message={serverError} />}
      <button type="submit">Register</button>
    </form>
  )
}
