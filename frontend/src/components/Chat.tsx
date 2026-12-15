import { useEffect, useRef, useState } from 'react'
import type { Customer, Payment } from '../types/operations'
import type { AIResponse } from '../types/ai'
import { Icon } from './UI'

type Message = { text: string, role: 'user' | 'assistant' | 'error', result?: AIResponse }

interface Props {
  customer?: Customer
  payment?: Payment
  draft: string
  edit: (value: string) => void
  send: (question: string) => Promise<AIResponse | undefined>
  busy: boolean
}

export function Chat({ customer, payment, draft, edit, send, busy }: Props) {
  const key = 'operations:chat:' + (customer?.id ?? 'general')
  const [messages, setMessages] = useState<Message[]>(() => {
    try { return JSON.parse(sessionStorage.getItem(key) || '[]') } catch { return [] }
  })
  const [waiting, setWaiting] = useState(false)
  const log = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    try { sessionStorage.setItem(key, JSON.stringify(messages)) } catch { /* Keep in memory */ }
    if (log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages, waiting, key])

  async function submit() {
    const text = draft.trim()
    if (!text || busy || waiting) return
    edit('')
    setWaiting(true)
    setMessages(old => [...old, {role:'user', text}])
    const result = await send(text)
    setMessages(old => [...old, result ? {role:'assistant', text:result.answer, result} :
      {role:'error', text:'AI service unavailable. Check the latest records before trying again.'}])
    setWaiting(false)
  }

  const who = customer && customer.name + ' (' + customer.email + ')'
  const actions = [
    ['payments', 'Show payments', who && 'Show payments for ' + who + '.'],
    ['book', 'Refund policy', 'What is our refund policy?'],
    ['customers', 'Check customer', who && 'Check the customer profile and subscription for ' + who + '.'],
    ['refund', 'Refund payment', who && payment && `${who} wants a refund for payment #${payment.id} (${payment.amount} ${payment.currency}). Handle it according to company policy.`],
  ] as const

  return <section className="chat card">
    <h2><Icon name="spark"/>AI Assistant {customer && <small>{customer.name}</small>}</h2>
    <div className="history" ref={log} role="log">
      {!messages.length && <div className="welcome">
        <div className="orbit"><Icon name="spark"/></div>
        <h3>How can I help?</h3>
        <p>Ask about a customer, review payments or check a policy.</p>
      </div>}
      {messages.map(({role,text,result},i) => <div className={'message ' + role} key={i}>
        <b>{role === 'user' ? 'You' : 'AI Assistant'}</b>
        <p>{role === 'assistant'
          ? text.split(/(\*\*[^*\n]+\*\*)/g).map((part, index) =>
              index % 2 ? <b key={index}>{part.slice(2, -2)}</b> : part)
          : text}</p>
        {result && <strong className={result.status}>
          {result.status === 'approval_required' ? 'Human approval required' : 'Completed'}
          {result.approval_id != null && ' · Approval #' + result.approval_id}
        </strong>}
      </div>)}
      {waiting && <p>Waiting for AI Assistant…</p>}
    </div>
    <div className="prompts">{actions.map(([icon,label,value]) =>
      <button key={label} disabled={!value || busy} onClick={() => {edit(value || ''); input.current?.focus()}}>
        <Icon name={icon}/>{label}{icon === 'refund' && payment && ' #' + payment.id}
      </button>)}</div>
    <form onSubmit={event => {event.preventDefault(); void submit()}}>
      <textarea id="question" aria-label="Message AI Assistant" ref={input} rows={2}
        placeholder="Ask the AI assistant…" value={draft} onChange={e => edit(e.target.value)}
        onKeyDown={e => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault()
            void submit()
          }
        }}/>
      <button className="primary" disabled={!draft.trim() || busy}>Send <Icon name="send"/></button>
    </form>
  </section>
}
