import { Link, Outlet } from 'react-router-dom'
import { AiPanel } from './AiPanel'
import { useAuth } from './auth'

// Top navigation by role, the page area, and the AI panel on every page.
export function Layout() {
  const { user, signOut } = useAuth()
  const isStaff = user?.role === 'CLAIMS_OFFICER' || user?.role === 'SENIOR_CLAIMS_MANAGER'
  return (
    <>
      <header style={{ display: 'flex', gap: 16, padding: 12, borderBottom: '1px solid #ddd' }}>
        <Link to="/">SecureShield</Link>
        <Link to="/plans">Plans</Link>
        {user?.role === 'CUSTOMER' && <Link to="/policies">My policies</Link>}
        {user?.role === 'CUSTOMER' && <Link to="/claims">My claims</Link>}
        {user && <Link to="/inbox">Inbox</Link>}
        {isStaff && <Link to="/staff/claims">Claims queue</Link>}
        {user?.role === 'ADMIN' && <Link to="/admin/ai">AI admin</Link>}
        <span style={{ marginLeft: 'auto' }}>
          {user ? <button onClick={signOut}>Sign out</button> : <Link to="/login">Sign in</Link>}
        </span>
        <AiPanel />
      </header>
      <main style={{ padding: 16 }}>
        <Outlet />
      </main>
    </>
  )
}
