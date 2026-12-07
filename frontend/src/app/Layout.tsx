import { Link, NavLink, Outlet } from 'react-router-dom'
import { AiPanel } from './AiPanel'
import { useAuth } from './auth'

// Top navigation by role, the page area, and the AI panel on every page.
export function Layout() {
  const { user, signOut } = useAuth()
  const isStaff = user?.role === 'CLAIMS_OFFICER' || user?.role === 'SENIOR_CLAIMS_MANAGER'
  return (
    <>
      <header className="site-header">
        {/* Inner row keeps the bar content at the page width; NavLink marks the active link */}
        <div className="site-header-inner">
          <Link to="/" className="brand">
            <span className="brand-mark" aria-hidden="true">
              S
            </span>
            Secure<span>Shield</span>
          </Link>
          <NavLink to="/plans">Plans</NavLink>
          {user?.role === 'CUSTOMER' && <NavLink to="/policies">My policies</NavLink>}
          {user?.role === 'CUSTOMER' && <NavLink to="/claims">My claims</NavLink>}
          {user && <NavLink to="/inbox">Inbox</NavLink>}
          {isStaff && <NavLink to="/staff/claims">Claims queue</NavLink>}
          {user?.role === 'ADMIN' && <NavLink to="/admin/ai">AI admin</NavLink>}
          <span className="nav-right">
            {user ? (
              <button className="secondary" onClick={signOut}>
                Sign out
              </button>
            ) : (
              <NavLink to="/login">Sign in</NavLink>
            )}
          </span>
          <AiPanel />
        </div>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
