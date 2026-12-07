import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import { api } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'

type Source = { document: string; section: string; version: string }
type Passage = Source & { text: string }
type AskReply = {
  mode: string
  answer: string | null
  confidence: string
  sources: Source[]
  passages?: Passage[]
  followUpRequired: boolean
  nextStep: string | null
  disclaimer: string
}

// Ask SecureShield: answers come only from approved documents, with sources and confidence.
export function AskTab() {
  const [question, setQuestion] = useState('')
  const ask = useMutation({
    mutationFn: (text: string) =>
      api<AskReply>('/ai/knowledge/ask', {
        method: 'POST',
        body: JSON.stringify({ question: text }),
      }),
  })
  const reply = ask.data

  return (
    <section>
      <h3>Ask SecureShield</h3>
      <textarea
        aria-label="Your question"
        maxLength={500}
        rows={3}
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        placeholder="e.g. What is the waiting period for existing conditions?"
      />
      <button disabled={!question.trim() || ask.isPending} onClick={() => ask.mutate(question)}>
        {ask.isPending ? 'Looking it up...' : 'Ask'}
      </button>
      {ask.isError && <ErrorBanner message={(ask.error as Error).message} />}
      {reply && <AskResult reply={reply} />}
    </section>
  )
}

// Show the answer, its confidence and sources, any fallback passages and the disclaimer.
function AskResult({ reply }: { reply: AskReply }) {
  return (
    <div>
      {reply.answer && <p>{reply.answer}</p>}
      {reply.mode === 'ANSWER' && <small>Confidence: {reply.confidence}</small>}
      {reply.sources.length > 0 && (
        <ul>
          {reply.sources.map((source) => (
            <li key={`${source.document}-${source.section}-${source.version}`}>
              {source.document}, {source.section} (version {source.version})
            </li>
          ))}
        </ul>
      )}
      {reply.passages?.map((passage) => (
        <blockquote key={`${passage.document}-${passage.section}`}>
          {passage.document}, {passage.section}: {passage.text}
        </blockquote>
      ))}
      {reply.followUpRequired && <p>Need more help? Please contact customer care.</p>}
      <small>{reply.disclaimer}</small>
    </div>
  )
}
