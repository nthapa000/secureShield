import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, ApiError, tokenStore } from '../../app/api'
import { ErrorBanner } from '../../app/ErrorBanner'
import { Loader } from '../../app/Loader'
import { label, type Claim } from './types'

// Upload one document as multipart (api() forces a JSON content type, so use fetch here).
async function uploadDocument(claimNo: string, type: string, file: File): Promise<Claim> {
  const form = new FormData()
  form.append('type', type)
  form.append('file', file)
  const headers = new Headers()
  const token = tokenStore.get()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch(`/api/claims/${claimNo}/documents`, {
    method: 'POST',
    body: form,
    headers,
  })
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const error = body?.error
    throw new ApiError(
      error?.code ?? 'INTERNAL_ERROR',
      error?.message ?? 'Upload failed. Please try again.',
      response.status,
      error?.details,
    )
  }
  return body as Claim
}

// Claim tracker: steps, documents and an upload control per due document.
export function ClaimDetailPage() {
  const { claimNo = '' } = useParams()
  const claim = useQuery({
    queryKey: ['claim', claimNo],
    queryFn: () => api<Claim>(`/claims/${claimNo}`),
  })
  if (claim.isPending) return <Loader />
  if (claim.isError) return <ErrorBanner message={claim.error.message} />
  const data = claim.data
  return (
    <section>
      <div className="page-head card-head">
        <div>
          <h1>Claim {data.claimNo}</h1>
          <p>
            {data.hospital}
            {data.hospital && data.memberName && ' · '}
            {data.memberName}
          </p>
        </div>
        <span className={`badge s-${data.status}`}>{label(data.status)}</span>
      </div>
      <div className="two-col">
        <div className="card">
          <h3>Tracker</h3>
          <ol className="timeline">
            {data.tracker.map((step) => (
              <li key={step.step} className={step.status === 'DONE' ? 'done' : 'pending'}>
                <div className="step-head">
                  <strong>{label(step.step)}</strong>
                </div>
                <div className="step-meta">
                  {step.status === 'DONE' ? `done ${step.date ?? ''}` : 'pending'}
                </div>
              </li>
            ))}
          </ol>
        </div>
        <div className="card">
          <h3>Documents</h3>
          {data.documents.length === 0 && <p className="muted">No documents needed yet.</p>}
          <ul className="doc-list">
            {data.documents.map((doc) => (
              <li key={doc.type} className="wrap">
                <span>{label(doc.type)}</span>
                <span className={`badge s-${doc.status}`}>{label(doc.status)}</span>
                {doc.status === 'DUE' && <UploadControl claimNo={data.claimNo} type={doc.type} />}
              </li>
            ))}
          </ul>
        </div>
      </div>
      <p>
        <Link to="/claims">Back to my claims</Link>
      </p>
    </section>
  )
}

// File picker and upload button for one due document.
function UploadControl({ claimNo, type }: { claimNo: string; type: string }) {
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const upload = useMutation({
    mutationFn: (chosen: File) => uploadDocument(claimNo, type, chosen),
    onSuccess: (claim) => queryClient.setQueryData(['claim', claimNo], claim),
  })
  return (
    <span className="upload-control">
      <input
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        onChange={(e) => setFile(e.target.files?.[0] ?? null)}
      />
      <button onClick={() => file && upload.mutate(file)} disabled={!file || upload.isPending}>
        Upload
      </button>
      {upload.isError && <ErrorBanner message={upload.error.message} />}
    </span>
  )
}
