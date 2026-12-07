import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from './auth'

// Show the page only to the listed roles; everyone else sees a sign-in or access message.
export function RequireRole({ roles, children }: { roles: string[]; children: ReactNode }) {
  const { user } = useAuth()
  if (!user)
    return (
      <p>
        Please <Link to="/login">sign in</Link> to continue.
      </p>
    )
  if (!roles.includes(user.role)) return <p>You do not have access to this page.</p>
  return <>{children}</>
}
