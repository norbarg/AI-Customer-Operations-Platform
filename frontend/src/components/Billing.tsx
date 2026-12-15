import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ApiError, createPayment, createSubscription, markFailed } from '../api/client'
import { plans, type Customer, type Subscription } from '../types/operations'
import { Avatar, Badge, Icon } from './UI'

interface Props {
  customer: Customer
  subscription?: Subscription
  close: () => void
  saved: (kind: 'payment' | 'subscription', id: number, warning?: string) => Promise<void>
}

function describe(error: unknown) {
  return error instanceof ApiError ? error.message : 'Connection interrupted. Refresh before retrying.'
}

export function Billing({customer, subscription, close, saved}: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const kind = subscription ? 'payment' : 'subscription'

  useEffect(() => {
    const element = dialog.current!
    element.showModal()
    return () => element.close()
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (saving) return
    const fields = new FormData(event.currentTarget)
    const value = (name: string) => String(fields.get(name) ?? '').trim()
    setSaving(true)
    setError('')
    try {
      if (!subscription) {
        const plan = plans.find(p => p === value('plan'))
        if (!plan) return
        const ends = value('ends')
        const result = await createSubscription({
          customer_id: customer.id,
          plan,
          seats: Number(value('seats')),
          ends_at: ends ? new Date(ends).toISOString() : null,
        })
        await saved('subscription', result.id)
        return
      }
      const payment = await createPayment({
        subscription_id: subscription.id,
        amount: value('amount'),
        currency: value('currency'),
        external_id: value('external') || null,
      })
      let warning
      if (fields.has('failed')) {
        try {
          await markFailed(payment.id)
        } catch (reason) {
          warning = 'Could not confirm failed status. ' + describe(reason)
        }
      }
      await saved('payment', payment.id, warning)
    } catch (reason) {
      setError('Could not create ' + kind + '. ' + describe(reason))
    } finally {
      setSaving(false)
    }
  }

  return <dialog ref={dialog} className="billing" aria-labelledby="billing-title"
    onCancel={event => { event.preventDefault(); if (!saving) close() }}>
    <h2 id="billing-title"><Icon name="payments"/>Test billing data
      <button aria-label="Close billing" disabled={saving} onClick={close}><Icon name="close"/></button>
    </h2>
    <div className="billing-info">
      <div><Avatar {...customer}/><span><b>{customer.name}</b><small>{customer.email}</small></span>
        <small>Customer #{customer.id}</small>
      </div>
      {subscription ? <>
        <div><b>{subscription.plan} plan · #{subscription.id}</b><Badge status={subscription.status}/></div>
        <small>{subscription.seats} {subscription.seats === 1 ? 'seat' : 'seats'} · Started {new Date(subscription.started_at).toLocaleDateString('en-US', {dateStyle:'medium'})}
          {subscription.ends_at && ' · Ends ' + new Date(subscription.ends_at).toLocaleString()}
        </small>
      </> : <p>No subscription</p>}
    </div>
    <form key={kind} onSubmit={submit}>
      <fieldset disabled={saving}>
        <legend>Create {kind}</legend>
        {subscription ? <>
          <div className="pair">
            <label>Amount<input name="amount" type="number" inputMode="decimal" min="0.01" max="9999999999.99" step="0.01" placeholder="0.00" required/></label>
            <label>Currency<input name="currency" defaultValue="USD" minLength={3} maxLength={3} pattern="\S{3}" required/></label>
          </div>
          <label>External ID (optional)<input name="external" maxLength={255}/></label>
          <label className="toggle"><input type="checkbox" name="failed"/>Mark as failed after creation</label>
        </> : <>
          <div className="pair">
            <label>Plan<select name="plan" required>{plans.map(p => <option key={p} value={p}>{p}</option>)}</select></label>
            <label>Seats<input name="seats" type="number" min="1" step="1" defaultValue={1} required/></label>
          </div>
          <label>End date (optional, local time)<input name="ends" type="datetime-local"/></label>
        </>}
        {error && <p role="alert">{error}</p>}
        <footer><button type="button" onClick={close}>Cancel</button>
          <button className="primary">{saving ? 'Saving…' : 'Create ' + kind}</button>
        </footer>
      </fieldset>
    </form>
  </dialog>
}
