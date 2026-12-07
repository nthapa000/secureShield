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

  if (!open)
    return (
      <button className="ai-toggle" onClick={() => setOpen(true)}>
        Ask AI
      </button>
    )
  return (
    <aside aria-label="AI assistant" className="ai-panel">
      <div className="ai-panel-head">
        <h2>AI assistant</h2>
        <button className="ai-close" onClick={() => setOpen(false)}>
          Close
        </button>
      </div>
      <nav className="ai-tabs" role="tablist">
        <button role="tab" aria-selected={tab === 'advisor'} onClick={() => setTab('advisor')}>
          Plan advisor
        </button>
        <button role="tab" aria-selected={tab === 'ask'} onClick={() => setTab('ask')}>
          Ask SecureShield
        </button>
      </nav>
      {!user ? (
        <p className="empty-state">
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
