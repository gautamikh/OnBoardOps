import { useState } from 'react'
import type { FormEvent } from 'react'

import { getOnboardingRequest } from '../api'
import type { OnboardingRequest } from '../api'

type OpenRequestProps = {
  disabled: boolean
  onLoaded: (request: OnboardingRequest) => void
  onBusyChange: (busy: boolean) => void
}

export default function OpenRequest({
  disabled,
  onLoaded,
  onBusyChange,
}: OpenRequestProps) {
  const [requestId, setRequestId] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (loading || disabled) return

    const id = requestId.trim()

    if (!id) {
      setError('Enter your saved request ID.')
      return
    }

    setLoading(true)
    onBusyChange(true)
    setError('')

    try {
      const request = await getOnboardingRequest(id)
      onLoaded(request)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Could not connect to the backend.',
      )
    } finally {
      setLoading(false)
      onBusyChange(false)
    }
  }

  return (
    <section className="card open-request" aria-labelledby="open-heading">
      <div className="card-heading">
        <h2 id="open-heading">Open saved request</h2>
        <p>Continue an existing onboarding request using its request ID.</p>
      </div>

      <form onSubmit={handleSubmit}>
        <fieldset disabled={disabled || loading}>
          <label htmlFor="saved-request-id">
            Request ID
            <input
              id="saved-request-id"
              type="text"
              value={requestId}
              onChange={(event) => setRequestId(event.target.value)}
              placeholder="Paste your request ID"
              required
            />
          </label>

          <button type="submit">
            {loading ? 'Opening…' : 'Open request'}
          </button>
        </fieldset>

        {loading && <p role="status">Loading saved request…</p>}

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </form>
    </section>
  )
}