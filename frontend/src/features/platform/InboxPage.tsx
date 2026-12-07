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
      <h1>Inbox</h1>
      {items.length === 0 && <p>No messages yet.</p>}
      <ul>
        {items.map((email) => (
          <li key={`${email.createdAt}-${email.subject}`}>
            <strong>{email.subject}</strong>{' '}
            <small>{new Date(email.createdAt).toLocaleString()}</small>
            <p>{email.body}</p>
          </li>
        ))}
      </ul>
    </section>
  )
}
