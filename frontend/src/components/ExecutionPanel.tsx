import { useState } from 'react'
import { apiRequest } from '../api'

type Ticket = { id: string; title: string; owner_team: string; status: string }

export default function ExecutionPanel({ planId }: { planId: string }) {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [loaded, setLoaded] = useState(false)

  async function load(execute: boolean) {
    if (busy) return
    setBusy(true); setError('')
    try {
      setTickets(await apiRequest<Ticket[]>(`/plans/${planId}/${execute ? 'execute' : 'tickets'}`, { method: execute ? 'POST' : 'GET' }))
      setLoaded(true)
    } catch (err) { setError(err instanceof Error ? err.message : 'Execution unavailable.') }
    finally { setBusy(false) }
  }

  return <section className="review-section">
    <h3>Execute approved plan</h3>
    <p className="hint">Creates local demo tickets through MCP. No messages, accounts, or external tickets are created. Retrying reuses the same tickets.</p>
    <div className="review-actions">
      <button disabled={busy} onClick={() => void load(true)}>Create demo tickets</button>
      <button disabled={busy} className="secondary-button" onClick={() => void load(false)}>Refresh tickets</button>
    </div>
    <p role="status">{busy ? 'Contacting tools…' : loaded ? `${tickets.length} demo tickets saved.` : ''}</p>
    {error && <p role="alert" className="error">{error}</p>}
    <ul className="ticket-list">{tickets.map(t => <li key={t.id}>
      <strong>{t.title}</strong><p>{t.owner_team} · {t.status}</p><small className="request-id">{t.id}</small>
    </li>)}</ul>
  </section>
}
