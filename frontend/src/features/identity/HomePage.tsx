import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { COVERS } from '../quote/types'
import { formatInr } from '../../app/money'

const AGE_MAX = 100
const MAX_CHILDREN = 2
// Same rules as the API: ages 18 to 100 for adults, 0 to 25 for children, 6-digit PIN.
const schema = z.object({
  selfAge: z.coerce.number().int().min(18).max(AGE_MAX),
  spouseAge: z.coerce.number().int().min(18).max(AGE_MAX).optional(),
  children: z.array(z.coerce.number().int().min(0).max(25)).max(MAX_CHILDREN),
  pin: z.string().regex(/^[1-9][0-9]{5}$/, 'PIN code must be 6 digits'),
  mobile: z.string().regex(/^[6-9][0-9]{9}$/, 'Mobile must be 10 digits starting 6 to 9'),
})

// Quick quote form: who is covered, where, how much; goes to the plans page.
export function HomePage() {
  const navigate = useNavigate()
  const [selfAge, setSelfAge] = useState('35')
  const [spouseAge, setSpouseAge] = useState('')
  const [children, setChildren] = useState<string[]>([])
  const [cover, setCover] = useState(COVERS[1])
  const [pin, setPin] = useState('')
  const [mobile, setMobile] = useState('')
  const [errors, setErrors] = useState<string[]>([])

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    const result = schema.safeParse({
      selfAge,
      spouseAge: spouseAge || undefined,
      children: children.filter(Boolean),
      pin,
      mobile,
    })
    if (!result.success)
      return setErrors(result.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`))
    const { selfAge: me, spouseAge: spouse, children: kids } = result.data
    const members = [
      `self:${me}`,
      ...(spouse ? [`spouse:${spouse}`] : []),
      ...kids.map((a) => `son:${a}`),
    ]
    navigate(`/plans?members=${members.join(',')}&cover=${cover}&pin=${pin}`)
  }
  return (
    <form onSubmit={submit}>
      <div className="hero">
        <h1>Health insurance for your family</h1>
        <p>Tell us who to cover and see plans with clear, engine-priced premiums.</p>
      </div>
      <div className="form-grid">
        <label>
          Your age <input value={selfAge} onChange={(e) => setSelfAge(e.target.value)} />
        </label>
        <label>
          {' '}
          Spouse age (optional){' '}
          <input value={spouseAge} onChange={(e) => setSpouseAge(e.target.value)} />
        </label>
        {[0, 1].map((i) => (
          <label key={i}>
            {' '}
            Child {i + 1} age (optional)
            <input
              value={children[i] ?? ''}
              onChange={(e) => {
                const next = [...children]
                next[i] = e.target.value
                setChildren(next)
              }}
            />
          </label>
        ))}
        <label>
          {' '}
          PIN code <input value={pin} onChange={(e) => setPin(e.target.value)} />
        </label>
        <label>
          {' '}
          Mobile <input value={mobile} onChange={(e) => setMobile(e.target.value)} />
        </label>
        <label>
          {' '}
          Cover
          <select value={cover} onChange={(e) => setCover(Number(e.target.value))}>
            {COVERS.map((c) => (
              <option key={c} value={c}>
                {formatInr(c)}
              </option>
            ))}
          </select>
        </label>
      </div>
      {errors.map((e) => (
        <p key={e} role="alert" className="field-error">
          {e}
        </p>
      ))}
      <button type="submit">See plans</button>
      <ul className="benefits">
        <li>Premiums come from one rating engine, the same on every page.</li>
        <li>No hidden charges: the full breakdown is shown before you buy.</li>
        <li>Simulated KYC and payments in this demo.</li>
      </ul>
    </form>
  )
}
