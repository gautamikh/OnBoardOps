import { useState } from 'react'
import type { FormEvent } from 'react'
import { apiRequest, createOnboardingRequest } from '../api'
import type { OnboardingInput, OnboardingRequest, PlanTask } from '../api'

type Preview = { request: OnboardingInput; tasks: PlanTask[] }
type Policy = { id: string; title: string; content: string }

export default function WorkspaceTools({ onLoaded, disabled, onBusyChange }: {
  onLoaded: (request: OnboardingRequest) => void
  disabled: boolean
  onBusyChange: (busy: boolean) => void
}) {
  const [requests, setRequests] = useState<OnboardingRequest[]>([])
  const [offset, setOffset] = useState(0)
  const [policies, setPolicies] = useState<Policy[]>([])
  const [preview, setPreview] = useState<Preview | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function run(action: () => Promise<void>) {
    if (busy || disabled) return
    setBusy(true); onBusyChange(true); setError(''); setMessage('')
    try { await action() }
    catch (err) { setError(err instanceof Error ? err.message : 'Operation failed.') }
    finally { setBusy(false); onBusyChange(false) }
  }

  function loadRequests(page: number) {
    void run(async () => {
      const rows = await apiRequest<OnboardingRequest[]>(`/onboarding-requests?limit=10&offset=${page}`)
      setRequests(rows); setOffset(page)
      if (!rows.length) setMessage('No requests on this page.')
    })
  }

  function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setPreview(null)
    void run(async () => {
      const result = await apiRequest<Preview>('/plans/from-employee', {
        method: 'POST', body: JSON.stringify(Object.fromEntries(data)),
      })
      setPreview(result)
    })
  }

  return (
    <section className="card workspace-tools" aria-label="Workspace tools">
      <h2>Your workspace</h2>
      <p className="hint">Browse saved requests, prepare local AI, or start from the demo employee directory.</p>
      <fieldset disabled={disabled || busy}>
        <div className="review-actions">
          <button type="button" onClick={() => loadRequests(0)}>Browse requests</button>
          <button type="button" className="secondary-button" onClick={() => void run(async () => {
            await apiRequest('/policies/seed', { method: 'POST' })
            setPolicies(await apiRequest<Policy[]>('/policies'))
            setMessage('Demo policies indexed. AI plans can now retrieve this evidence.')
          })}>Index demo policies</button>
          <button type="button" className="secondary-button" onClick={() => void run(async () => {
            const rows = await apiRequest<Policy[]>('/policies')
            setPolicies(rows)
            if (!rows.length) setMessage('No policies indexed yet.')
          })}>View policies</button>
        </div>
        {requests.length > 0 && <>
          <ul className="request-list">{requests.map(request => <li key={request.id}>
            <div><strong>{request.employee_name}</strong><p>{request.job_title} · {request.start_date}</p></div>
            <button type="button" onClick={() => onLoaded(request)}>Open</button>
          </li>)}</ul>
        </>}
        {(requests.length > 0 || offset > 0) && <div className="review-actions">
          <button type="button" disabled={offset === 0} onClick={() => loadRequests(Math.max(0, offset - 10))}>Previous</button>
          <button type="button" disabled={requests.length < 10} onClick={() => loadRequests(offset + 10)}>Next</button>
        </div>}
        {policies.length > 0 && <details><summary>Indexed policy passages ({policies.length})</summary>
          {policies.map(p => <article key={p.id}><h3>{p.title}</h3><p>{p.content}</p></article>)}
        </details>}
        <details>
          <summary>Start from employee directory (MCP)</summary>
          <form onSubmit={lookup}>
            <div className="form-grid">
              <label>Employee ID<input name="employee_id" defaultValue="EMP-001" pattern="EMP-[0-9]{3}" required /></label>
              <label>Job title<input name="job_title" defaultValue="Backend Engineer" maxLength={120} required /></label>
              <label>Start date<input name="start_date" type="date" required /></label>
            </div>
            <button type="submit">Look up and preview</button>
          </form>
          {preview && <div className="success">
            <h3>{preview.request.employee_name}</h3>
            <p>{preview.request.department} · {preview.request.location}</p>
            <ul>{preview.tasks.map((t, i) => <li key={i}>{t.title} · {t.due_date}</li>)}</ul>
            <p className="hint">Rules-based preview only. Save the request, then choose rules or AI for its saved plan.</p>
            <button type="button" onClick={() => void run(async () => {
              onLoaded(await createOnboardingRequest(preview.request))
            })}>Save this employee request</button>
          </div>}
        </details>
      </fieldset>
      <p role="status">{busy ? 'Working… Local model loading can take a few minutes.' : message}</p>
      {error && <p className="error" role="alert">{error}</p>}
    </section>
  )
}
