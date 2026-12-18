import type { ReactNode } from 'react'
import type { Decision, Operations } from '../api/client'
import type { Approval, CustomerRequest, Payment } from '../types/operations'
import { Icon, Badge } from './UI'

export interface Selection {
  request?: number
  payment?: number
  approval?: number
  task?: number
}

interface Props {
  data?: Operations
  request?: CustomerRequest
  payment?: Payment
  selection: Selection
  select: (s: Selection) => void
  decide: (a: Approval, decision: Decision) => void
  canReview: boolean
  busy: boolean
}

function Actions({approval, canReview, decide}: Props & {approval: Approval}) {
  if (approval.status !== 'pending') return null
  return <div className="actions" onClick={e => e.stopPropagation()}>
    <button disabled={!canReview} onClick={() => decide(approval,'approve')}><Icon name="check"/>Approve</button>
    <button disabled={!canReview} onClick={() => decide(approval,'reject')}><Icon name="close"/>Reject</button>
  </div>
}

function amount(a: Approval) {
  const { refund_amount, currency } = a.payload
  return refund_amount == null ? '' : [refund_amount, currency].join(' ')
}

function date(value: string) {
  return new Date(value).toLocaleDateString('en-US',{month:'short', day:'numeric', year:'numeric'})
}

function Item({icon, title, subtitle, status, children, expanded}: {
  icon: 'payments'|'requests'|'tasks'|'approvals', title:string, subtitle:string,
  status:string, children: ReactNode, expanded?:boolean
}) {
  return <details open={expanded}>
    <summary>
      <span className={'symbol ' + icon}><Icon name={icon}/></span>
      <span><b>{title}</b><small title={subtitle}>{subtitle}</small></span>
      <Badge status={status}/>
    </summary>
    <div className="detail">{children}</div>
  </details>
}

export function Case(props: Props) {
  const {data,request:r,payment:p,selection} = props
  const tasks = data?.tasks.items.filter(t => t.request_id === r?.id) ?? []
  const approvals = data?.approvals.items.filter(a => a.request_id === r?.id) ?? []
  const linked = approvals.some(a => a.payload.payment_id === p?.id && p)
  return <section className="case card">
    <h2><Icon name="case"/>Current case</h2>
    <div className="flow">
      {!data ? <p>Loading case…</p> : <>
        {r ? <Item key={r.id} icon="requests" title={'Request #' + r.id} status={r.status} subtitle={r.subject}>
          {r.content}<p>{r.type} · {r.priority} priority · {date(r.created_at)}</p>
        </Item> : <p>{data.requests.error || 'No request selected'}</p>}
        {tasks.map(t => <Item key={'t'+t.id} icon="tasks" title={'Task #' + t.id} status={t.status} subtitle={t.title}
          expanded={selection.task === t.id}>{t.description || t.title}</Item>)}
        {!tasks.length && r && <p>{data.tasks.error || 'No tasks'}</p>}
        {approvals.map(a => <div key={a.id}>
          <Item icon="approvals" title={'Approval #' + a.id} status={a.status}
            subtitle={a.action_type + ' ' + amount(a)} expanded={selection.approval === a.id && a.status === 'pending'}>
            {String(a.payload.reason ?? JSON.stringify(a.payload))}
            {a.reviewed_by != null && <p>Reviewer #{a.reviewed_by} {a.review_comment}</p>}
          </Item>
          <Actions {...props} approval={a}/>
        </div>)}
        {!approvals.length && r && <p>{data.approvals.error || 'No approvals'}</p>}
        {p ? <Item icon="payments" title={(linked ? 'Payment #' : 'Selected payment #') + p.id}
          subtitle={p.amount + ' ' + p.currency} status={p.status}>
          {p.external_id} · Subscription #{p.subscription_id} · {date(p.paid_at)}
          {p.fraud_flagged && ' · Fraud flagged'}
        </Item> : <p>{data.payments.error || (data.payments.items.length ? 'No payment selected' : 'No payment available')}</p>}
      </>}
    </div>
  </section>
}

const columns = {
  payments: ['Payment ID','Amount','Status','External ID','Paid on','Action'],
  requests: ['Request ID','Subject','Status','Type','Priority','Created'],
  tasks: ['Task ID','Title','Status','Request','Assigned to','Priority'],
  approvals: ['Approval ID','Action','Status','Request','Reason','Review'],
}

export type Tab = keyof typeof columns

export function Records(props: Props & {usePayment:() => void, tab: Tab, setTab:(tab:Tab) => void}) {
  const {tab,setTab} = props
  const {data,select,selection,request,payment,busy} = props
  const group = data?.[tab]

  function row(id:number, active:boolean, onSelect:()=>void, cells:ReactNode[]) {
    return <tr key={id} aria-selected={active} onClick={() => !busy && onSelect()}>
      <td><button disabled={busy}>#{id}</button></td>
      {cells.map((cell,i) => <td key={i}>{cell}</td>)}
    </tr>
  }

  function choosePayment(p: Payment) {
    const related = data?.approvals.items.find(a => a.payload.payment_id === p.id)
    select({payment:p.id,request:related?.request_id,approval:related?.id})
  }

  return <section className="records card">
    <nav aria-label="Customer records">
      {(Object.keys(columns) as Tab[]).map(name => <button key={name} aria-pressed={tab === name} onClick={() => setTab(name)}>
        <Icon name={name}/>{name}<span className="count">{data?.[name].error ? '!' : data?.[name].items.length ?? '…'}</span>
      </button>)}
    </nav>
    <div className="scroll" key={tab === 'payments' ? data?.payments.items[0]?.id : tab}>
      {!group ? <p>Loading {tab}…</p> : group.error ? <p role="alert">{group.error}</p> :
        !group.items.length ? <p>No {tab} for this customer</p> : null}
      {!!group?.items.length && data && <table>
        <thead><tr>{columns[tab].map(label => <th key={label}>{label}</th>)}</tr></thead>
        <tbody>
          {tab === 'payments' && data.payments.items.map(p => row(p.id,p.id === payment?.id,() => choosePayment(p),[
            <b>{p.amount} {p.currency}</b>, <Badge status={p.status}/>, <span title={p.external_id ?? ''}>{p.external_id || '—'}</span>,
            new Date(p.paid_at).toLocaleString('en-US', {dateStyle:'medium', timeStyle:'short'}),
            <button disabled={busy} onClick={e => {e.stopPropagation(); choosePayment(p); props.usePayment()}}>Use in chat <Icon name="arrow"/></button>,
          ]))}
          {tab === 'requests' && data.requests.items.map(r => row(r.id,r.id === request?.id,() => select({request:r.id}),[
            <span title={r.content}>{r.subject}</span>, <Badge status={r.status}/>,r.type,r.priority,date(r.created_at),
          ]))}
          {tab === 'tasks' && data.tasks.items.map(t => row(t.id,t.id === selection.task,() => select({request:t.request_id,task:t.id}),[
            t.title,<Badge status={t.status}/>,'#'+t.request_id,data.users.items.find(u => u.id === t.assigned_to)?.name ?? (t.assigned_to ? '#'+t.assigned_to : 'Unassigned'),t.priority,
          ]))}
          {tab === 'approvals' && data.approvals.items.map(a => row(a.id,a.id === selection.approval,() => select({request:a.request_id,approval:a.id}),[
            a.action_type + ' ' + amount(a),<Badge status={a.status}/>,'#'+a.request_id,
            <span title={String(a.payload.reason ?? '')}>{String(a.payload.reason ?? '—')}</span>,
            a.status === 'pending' ? <Actions {...props} approval={a}/> : a.review_comment || '—',
          ]))}
        </tbody>
      </table>}
    </div>
  </section>
}
