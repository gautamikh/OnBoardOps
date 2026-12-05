import { useState } from 'react'
import type { FormEvent } from 'react'

import { createOnboardingRequest } from './api'
import type { OnboardingInput, OnboardingRequest } from './api'

import OpenRequest from './components/OpenRequest'
import PlanPanel from './components/PlanPanel'
import WorkspaceTools from './components/WorkspaceTools'

import './App.css'

const fields = [
  { name: 'employee_name', label: 'Employee name', maxLength: 120 },
  { name: 'job_title', label: 'Job title', maxLength: 120 },
  { name: 'department', label: 'Department', maxLength: 80 },
  { name: 'location', label: 'Location', maxLength: 80 },
] as const

function App() {
  const [saving, setSaving] = useState(false)
  const [opening, setOpening] = useState(false)
  const [toolsBusy, setToolsBusy] = useState(false)
  const [error, setError] = useState('')
  const [savedRequest, setSavedRequest] =
    useState<OnboardingRequest | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (saving || opening || toolsBusy || savedRequest) return

    const data = new FormData(event.currentTarget)

    const input: OnboardingInput = {
      employee_name: String(data.get('employee_name') ?? '').trim(),
      job_title: String(data.get('job_title') ?? '').trim(),
      department: String(data.get('department') ?? '').trim(),
      location: String(data.get('location') ?? '').trim(),
      start_date: String(data.get('start_date') ?? ''),
    }

    setError('')

    if (Object.values(input).some((value) => value.length === 0)) {
      setError('Please complete every field.')
      return
    }

    setSaving(true)

    try {
      const result = await createOnboardingRequest(input)
      setSavedRequest(result)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Something went wrong.',
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="page">
      <header className="page-header">
        <span className="brand">OnboardOps</span>
        <span className="environment">Local workspace</span>
      </header>

      <section className="intro">
        <p className="eyebrow">EMPLOYEE ONBOARDING</p>
        <h1>A thoughtful start for every new joiner.</h1>
        <p>
          Create a request, prepare a plan, and coordinate the next steps.
        </p>
      </section>

      {!savedRequest && <WorkspaceTools
        onLoaded={setSavedRequest} disabled={saving || opening} onBusyChange={setToolsBusy}
      />}
      {savedRequest && <button className="secondary-button back-button" onClick={() => {
        setSavedRequest(null); setError('')
      }}>Back to workspace</button>}
      {!savedRequest && (
        <OpenRequest
          disabled={saving || toolsBusy}
          onLoaded={setSavedRequest}
          onBusyChange={setOpening}
        />
      )}

      <section className="card" aria-labelledby="request-heading">
        <div className="card-heading">
          <h2 id="request-heading">
            {savedRequest
              ? 'Saved onboarding request'
              : 'New onboarding request'}
          </h2>

          <p>
            {savedRequest
              ? 'Review the saved details and continue with the plan below.'
              : 'Use fictional employee details while developing.'}
          </p>
        </div>

        {!savedRequest && (
          <form onSubmit={handleSubmit}>
            <fieldset disabled={saving || opening || toolsBusy}>
              <div className="form-grid">
                {fields.map((field) => (
                  <label key={field.name} htmlFor={field.name}>
                    {field.label}
                    <input
                      id={field.name}
                      name={field.name}
                      type="text"
                      required
                      maxLength={field.maxLength}
                    />
                  </label>
                ))}

                <label htmlFor="start_date">
                  Start date
                  <input
                    id="start_date"
                    name="start_date"
                    type="date"
                    required
                  />
                </label>
              </div>

              <button type="submit">
                {saving ? 'Saving request…' : 'Create request'}
              </button>
            </fieldset>

            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
          </form>
        )}

        {savedRequest && (
          <section className="success" role="status">
            <h3>{savedRequest.employee_name}</h3>

            <dl>
              <dt>Job title</dt>
              <dd>{savedRequest.job_title}</dd>

              <dt>Department</dt>
              <dd>{savedRequest.department}</dd>

              <dt>Location</dt>
              <dd>{savedRequest.location}</dd>

              <dt>Start date</dt>
              <dd>
                <time dateTime={savedRequest.start_date}>
                  {savedRequest.start_date}
                </time>
              </dd>

              <dt>Request status</dt>
              <dd>{savedRequest.status}</dd>

              <dt>Request ID</dt>
              <dd className="request-id">{savedRequest.id}</dd>
            </dl>

            <p className="hint">
              Keep this request ID to reopen your work after refreshing
              the browser.
            </p>
          </section>
        )}
      </section>

      {savedRequest && (
        <PlanPanel
          key={savedRequest.id}
          requestId={savedRequest.id}
        />
      )}
    </main>
  )
}

export default App