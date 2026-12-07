import { useQuery } from '@tanstack/react-query'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'

type Email = { subject: string; body: string; createdAt: string }

// Inbox: the simulated emails (quote saved, policy issued, OTP, reminders), newest first.
export function InboxPage() {
  const inbox = useQuery({
    queryKey: ['inbox'],
    queryFn: () => api<{ items: Email[] }>('/me/inbox'),
  })

  if (inbox.isLoading) return <Loader />
  if (inbox.error) return <ErrorBanner message={inbox.error.message} />
  const items = inbox.data?.items ?? []

  return (
    <section>
      <div className="page-head">
        <h1>Inbox</h1>
        <p>Simulated emails: quotes, policies, one-time codes and reminders, newest first.</p>
      </div>
      {items.length === 0 && <p className="empty-state">No messages yet.</p>}
      {items.map((email) => (
        <div className="card" key={`${email.createdAt}-${email.subject}`}>
          <div className="row" style={{ justifyContent: 'space-between' }}>
            <strong>{email.subject}</strong>
            <small>{new Date(email.createdAt).toLocaleString()}</small>
          </div>
          <p style={{ margin: '6px 0 0', whiteSpace: 'pre-line' }}>{email.body}</p>
        </div>
      ))}
    </section>
  )
}
