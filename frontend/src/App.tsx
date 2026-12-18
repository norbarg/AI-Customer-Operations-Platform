import { useEffect, useState } from 'react'
import { customers, loadOperations, review, type Decision, type List, type Operations } from './api/client'
import { askAI } from './api/ai'
import type { Customer, Approval } from './types/operations'
import { Chat } from './components/Chat'
import { Billing } from './components/Billing'
import { Avatar, Badge, Icon } from './components/UI'
import { Case, Records, type Selection, type Tab } from './components/Records'
import './App.css'

async function snapshot(selected: Customer | undefined, signal: AbortSignal) {
  const people = await customers(signal)
  const customer = people.error ? selected :
    people.items.find(c => c.id === selected?.id)
  const data = await loadOperations(customer?.id, signal)
  return {people, customer, data}
}

function Directory({people, customer, plans, select, busy, openBilling}: {
  people?: List<Customer>, customer?: Customer, plans?: Operations['subscriptions'],
  select: (c: Customer) => void, busy: boolean, openBilling: () => void
}) {
  const [query,setQuery] = useState('')
  const matches = people?.items.filter(c =>
    [c.name,c.email,c.company_name,'#' + c.id].join(' ').toLowerCase().includes(query.toLowerCase().trim()))
  return <section className="directory card">
    <h2><Icon name="customers"/>Customers <span className="count">{people?.items.length ?? '…'}</span></h2>
    <label className="search"><Icon name="search"/><input type="search" placeholder="Search customers" aria-label="Search customers"
      value={query} onChange={e => setQuery(e.target.value)}/></label>
    <div className="people">
      {!matches?.length && <p>{!people ? 'Loading customers…' : people.error || (query ? 'No matches' : 'No customers')}</p>}
      {matches?.map(c => <button key={c.id} disabled={busy} aria-pressed={customer?.id === c.id} onClick={() => select(c)}>
        <Avatar {...c}/><span><b>{c.name}</b><small>{c.email}</small></span>
        {customer?.id === c.id && <Icon name="check"/>}
      </button>)}
    </div>
    {customer && <div className="profile">
      <div><b>{customer.name}</b><small>Customer #{customer.id}</small></div>
      <small>{[customer.email, customer.company_name].filter(Boolean).join(' · ')}</small>
      {!plans?.items.length && <p>{plans ? plans.error || 'No subscription' : 'Loading subscription…'}</p>}
      {plans?.items.map(s => <div key={s.id} title={`Subscription #${s.id} · ${s.seats} seats`}>
        <Icon name="layers"/><span>{s.plan} plan</span><Badge status={s.status}/>
      </div>)}
      {plans && !plans.error && !people?.error && <button className="billing-launch" disabled={busy}
        onClick={openBilling} aria-haspopup="dialog" title={`Test billing data for ${customer.name} (#${customer.id})`}>
        <Icon name="payments"/>{plans.items.length ? 'Billing · Create payment' : 'Create subscription'}
      </button>}
    </div>}
  </section>
}

export default function App() {
  const [state,setState] = useState<Awaited<ReturnType<typeof snapshot>>>()
  const [loading,setLoading] = useState(true)
  const [action,setAction] = useState('')
  const [notice,setNotice] = useState('')
  const [draft,setDraft] = useState('')
  const [selection,select] = useState<Selection>({})
  const [billing,setBilling] = useState(false)
  const [tab,setTab] = useState<Tab>('payments')
  const [reviewerId,setReviewer] = useState<number>()
  const {people,customer,data} = state ?? {}
  const users = data?.users.items.filter(u => u.is_active) ?? []
  const reviewer = users.find(u => u.id === reviewerId) ?? (users.length === 1 ? users[0] : undefined)
  const busy = loading || !!action

  useEffect(() => {
    const controller = new AbortController()
    snapshot(undefined, controller.signal).then(result => {
      if (!controller.signal.aborted) {
        setState(result)
        setLoading(false)
      }
    })
    return () => controller.abort()
  }, [])

  async function refresh(next: Customer | null | undefined = customer, afterAI?: {approval?: number | null}) {
    setLoading(true)
    const switching = next?.id !== customer?.id
    if (switching) {
      setDraft('')
      select({})
      setState(undefined)
    }
    const result = await snapshot(next ?? undefined, new AbortController().signal)
    setState(result)
    const paymentMissing = selection.payment != null && !result.data.payments.error &&
      !result.data.payments.items.some(p => p.id === selection.payment)
    if (result.customer?.id !== next?.id) {
      setDraft('')
      select({})
    } else if (paymentMissing && !switching) {
      select(current => ({...current, payment: undefined}))
    } else if (afterAI && !result.data.requests.error) {
      const approval = result.data.approvals.items.find(a => a.id === afterAI.approval)
      const changed = result.data.requests.items.find(r =>
        !data?.requests.items.some(old => old.id === r.id && old.status === r.status))
      if (approval || changed) select({
        request: approval?.request_id ?? changed?.id,
        approval: approval?.id,
        payment: selection.payment,
      })
    }
    const failed = result.people.error || Object.values(result.data).some(group => group.error)
    setNotice(failed ? 'Some data unavailable' : switching ? '' :
      paymentMissing ? 'Selected payment is no longer available.' : 'Backend state refreshed')
    setLoading(false)
    return result
  }

  async function billingSaved(kind: 'payment' | 'subscription', id: number, warning?: string) {
    const result = await refresh()
    const records = kind === 'payment' ? result.data.payments : result.data.subscriptions
    const visible = result.customer?.id === customer?.id && records.items.some(item => item.id === id)
    const message = (kind === 'payment' ? 'Payment' : 'Subscription') + ' #' + id + ' created.'
    setNotice([message, warning, !visible && 'Refresh to check the record.'].filter(Boolean).join(' '))
    if (kind === 'payment') {
      setTab('payments')
      if (visible) select({payment:id})
    }
    if (kind === 'payment' || !visible) setBilling(false)
  }

  async function send(question: string) {
    setNotice('')
    setAction('Waiting for AI…')
    let result
    try {
      result = await askAI(question, customer, payment)
      return result
    } finally {
      await refresh(customer, result ? {approval: result.approval_id} : undefined)
      setAction('')
    }
  }

  async function decide(a: Approval, decision: Decision) {
    if (!reviewer || busy) return
    setAction('Submitting review…')
    select({request:a.request_id, approval:a.id})
    const result = await review(a.id, decision, reviewer.id).catch(() => undefined)
    await refresh()
    if (!result) setNotice('Review could not be confirmed. Check the latest status.')
    setAction('')
  }

  const request = data?.requests.items.find(r => r.id === selection.request) ??
    (selection.payment == null ? data?.requests.items[0] : undefined)
  const linked = data?.approvals.items.filter(a => a.request_id === request?.id) ?? []
  const focus = linked.find(a => a.id === selection.approval) ?? linked[0]
  const payment = data?.payments.items.find(p => p.id === selection.payment)
  const casePayment = data?.payments.items.find(p => p.id === focus?.payload.payment_id)

  function usePayment() {
    setDraft('Refund this payment according to company policy.')
    document.getElementById('question')?.focus()
  }

  const props = {data, request, payment, select, selection, decide, canReview:!!reviewer && !busy, busy}
  return <>
    <header>
      <span className="brand"><Icon name="layers"/></span>
      <h1>AI Customer Operations</h1>
      <span className="notice" role="status">{loading ? 'Loading…' : action || notice}</span>
      <button className="refresh" disabled={busy} onClick={() => refresh()}><Icon name="refresh"/>Refresh</button>
      <label className="reviewer">
        {reviewer && <Avatar {...reviewer}/>}
        <span><small>Reviewer</small>
          <select aria-label="Reviewer" value={reviewer?.id ?? ''} disabled={!users.length || busy}
            onChange={e => setReviewer(Number(e.target.value))}>
            <option disabled value="">{!data ? 'Loading…' : data.users.error || (users.length ? 'Select reviewer' : 'No active users')}</option>
            {users.map(u => <option key={u.id} value={u.id}>{u.name}</option>)}
          </select>
        </span>
      </label>
    </header>
    <main>
      <Directory people={people} customer={customer} plans={data?.subscriptions} busy={busy}
        openBilling={() => setBilling(true)}
        select={c => {if (c.id !== customer?.id) void refresh(c)}}/>
      {billing && customer && data && <Billing customer={customer} subscription={data.subscriptions.items[0]}
        close={() => setBilling(false)} saved={billingSaved}/>}
      <Chat key={customer?.id ?? 'general'} customer={customer} payment={payment} draft={draft} edit={setDraft}
        busy={busy} send={send} clearCustomer={() => refresh(null)}
        clearPayment={() => select({...selection, payment:undefined})}/>
      <Case key={request?.id ?? 'none'} {...props} payment={casePayment ?? payment}/>
      <Records {...props} tab={tab} setTab={setTab} usePayment={usePayment}/>
    </main>
  </>
}
