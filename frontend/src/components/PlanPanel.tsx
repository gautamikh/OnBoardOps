import { useState } from 'react'

import { apiRequest, getPlan } from '../api'
import ExecutionPanel from './ExecutionPanel'
import type { SavedPlan } from '../api'
import ReviewControls from './ReviewControls'

type PlanPanelProps = {
  requestId: string
}

export default function PlanPanel({ requestId }: PlanPanelProps) {
  const [plan, setPlan] = useState<SavedPlan | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [reviewBusy, setReviewBusy] = useState(false)
  const [mode, setMode] = useState<'rules' | 'ai'>('rules')

  async function handleLoadPlan() {
    if (loading || reviewBusy) return

    setLoading(true)
    setError('')

    try {
      const result = plan
        ? await getPlan(requestId)
        : await apiRequest<SavedPlan>(`/onboarding-requests/${requestId}/plan?mode=${mode}`, { method: 'POST' })

      setPlan(result)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not connect to the backend. Please try again.',
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="card plan-panel" aria-labelledby="plan-heading">
      <div className="plan-header">
        <div>
          <p className="eyebrow">NEXT STEP</p>
          <h2 id="plan-heading">Onboarding plan</h2>
        </div>

        {plan && <span className="plan-status">{plan.status}</span>}
      </div>

      <p className="hint">
        Prepare tasks for HR, IT, and the hiring manager.
        Generating a plan does not execute its tasks.
      </p>

      {!plan && <label>Planning mode
        <select value={mode} disabled={loading} onChange={event => setMode(event.target.value as 'rules' | 'ai')}>
          <option value="rules">Rules-based demo (instant)</option>
          <option value="ai">Local AI + policy evidence (Ollama)</option>
        </select>
        <span className="hint">An existing saved plan is always reused. Use a new request to try another mode.</span>
      </label>}
      <button
        type="button"
        onClick={handleLoadPlan}
        disabled={loading || reviewBusy}
      >
        {loading
          ? 'Loading plan…'
          : plan
            ? 'Refresh saved plan'
            : 'Generate plan'}
      </button>

      <p className="hint" role="status">
        {loading ? 'Preparing plan… Local AI may take a few minutes on CPU.' : ''}
      </p>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {plan && (
        <>
          <p className="hint">
            Plan ID: <span className="request-id">{plan.id}</span>
          </p>

          {plan.tasks.length === 0 ? (
            <p>This plan has no tasks.</p>
          ) : (
            <div
              className="table-scroll"
              role="region"
              aria-label="Onboarding tasks"
              tabIndex={0}
            >
              <table className="task-table">
                <caption>Tasks in the saved onboarding plan</caption>
                <thead>
                  <tr>
                    <th scope="col">Task</th>
                    <th scope="col">Owner</th>
                    <th scope="col">Due date</th>
                  </tr>
                </thead>
                <tbody>
                  {plan.tasks.map((task, index) => (
                    <tr key={`${plan.id}-${index}`}>
                      <td>{task.title}</td>
                      <td>{task.owner_team}</td>
                      <td>
                        <time dateTime={task.due_date}>
                          {task.due_date}
                        </time>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <p className="hint">
            Mode: {plan.generation_mode}{plan.model_name ? ` · ${plan.model_name}` : ''}. Dates are calendar dates. Review all tasks before approval.
          </p>
          {plan.sources?.length > 0 && <details>
            <summary>Retrieved policy evidence ({plan.sources.length})</summary>
            {plan.sources.map(source => <article key={source.id}>
              <h3>{source.title}</h3><p>{source.content}</p>
              <small>Supports tasks: {plan.tasks.map((task, index) => task.source_ids?.includes(source.id) ? index + 1 : null).filter(Boolean).join(', ') || 'retrieved context only'}</small>
            </article>)}
            <p className="hint">Citations identify supplied passages; they do not prove the AI interpreted them correctly.</p>
          </details>}
          <ReviewControls
            key={plan.id}
            plan={plan}
            disabled={loading}
            onPlanUpdated={setPlan}
            onBusyChange={setReviewBusy}
          />
          {plan.status === 'approved' && <ExecutionPanel planId={plan.id} />}
        </>
      )}
    </section>
  )
}