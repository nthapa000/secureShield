import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../app/api'
import { useAuth, type User } from '../../app/auth'
import { ErrorBanner } from '../../app/ErrorBanner'

const STAFF_HOME: Record<string, string> = {
  CLAIMS_OFFICER: '/staff/claims',
  SENIOR_CLAIMS_MANAGER: '/staff/claims',
  UNDERWRITER: '/staff/proposals',
  ADMIN: '/admin/ai',
}

// Sign in with email or mobile; land by role, or go back to the page that asked for login.
export function LoginPage() {
  const [login, setLogin] = useState('')
  const [password, setPassword] = useState('')
  const [params] = useSearchParams()
  const { signIn } = useAuth()
  const navigate = useNavigate()
  const submit = useMutation({
    mutationFn: () =>
      api<{ user: User; accessToken: string }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ login, password }),
      }),
    onSuccess: ({ user, accessToken }) => {
      signIn(user, accessToken)
      navigate(params.get('next') ?? STAFF_HOME[user.role] ?? '/policies')
    },
  })
  return (
    <form
      className="auth-form"
      onSubmit={(e) => {
        e.preventDefault()
        submit.mutate()
      }}
    >
      <h1>Sign in</h1>
      <p className="lead">Welcome back. Sign in to see your policies and claims.</p>
      <label>
        Email or mobile <input value={login} onChange={(e) => setLogin(e.target.value)} />
      </label>
      <label>
        {' '}
        Password{' '}
        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </label>
      {submit.error && <ErrorBanner message={submit.error.message} />}
      <button type="submit" disabled={submit.isPending}>
        Sign in
      </button>
      <p className="auth-switch">
        New here? <Link to="/register">Create an account</Link>
      </p>
    </form>
  )
}
