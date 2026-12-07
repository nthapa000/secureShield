import { useState } from 'react'
import { Link } from 'react-router-dom'
import { AdvisorTab } from '../features/advisor/AdvisorTab'
import { AskTab } from '../features/knowledge/AskTab'
import { useAuth } from './auth'

type Tab = 'advisor' | 'ask'

// Slide-over with two tabs: the plan advisor (Track B) and Ask SecureShield (Track C).
export function AiPanel() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<Tab>('advisor')

  if (!open) return <button onClick={() => setOpen(true)}>Ask AI</button>
  return (
    <aside
      aria-label="AI assistant"
      style={{
        position: 'fixed',
        right: 0,
        top: 0,
        width: 380,
        height: '100%',
        background: '#fff',
        borderLeft: '1px solid #ccc',
        padding: 16,
      }}
    >
      <button onClick={() => setOpen(false)}>Close</button>
      <nav>
        <button onClick={() => setTab('advisor')}>Plan advisor</button>
        <button onClick={() => setTab('ask')}>Ask SecureShield</button>
      </nav>
      {!user ? (
        <p>
          Please <Link to="/login">sign in</Link> to use the assistant.
        </p>
      ) : tab === 'advisor' ? (
        <AdvisorTab />
      ) : (
        <AskTab />
      )}
    </aside>
  )
}
