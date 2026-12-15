import type { Approval, Customer, CustomerRequest, Payment, PaymentCreate, Reviewer, Subscription, SubscriptionCreate, Task } from '../types/operations'

const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {}

export async function request<T>(path: string, body?: object, signal?: AbortSignal, method: 'POST' | 'PATCH' = 'POST'): Promise<T> {
  const response = await fetch(base + path, {
    signal: AbortSignal.any([AbortSignal.timeout(body ? 180000 : 15000), ...(signal ? [signal] : [])]),
    ...(body && {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  })
  if (!response.ok) {
    const error = response.status < 500 ? await response.json().catch(() => null) : null
    const detail = error?.detail
    const message = Array.isArray(detail)
      ? detail.map(e => [e.loc?.at(-1), e.msg].filter(Boolean).join(': ')).join('. ')
      : typeof detail === 'string' ? detail : ''
    throw new ApiError(message.slice(0, 400) || 'HTTP ' + response.status)
  }
  return response.json()
}

export type Decision = 'approve' | 'reject'

export const createSubscription = (body: SubscriptionCreate) => request<Subscription>('/subscriptions', body)
export const createPayment = (body: PaymentCreate) => request<Payment>('/payments', body)
export const markFailed = (id: number) =>
  request<Payment>('/payments/' + id, {status: 'failed'}, undefined, 'PATCH')

export function review(id: number, decision: Decision, reviewed_by: number) {
  return request<Approval>(`/approvals/${id}/${decision}`, { reviewed_by })
}

export interface List<T> {
  items: T[]
  error?: string
}

async function list<T>(path: string, signal: AbortSignal): Promise<List<T>> {
  try {
    const items = await request<T[]>('/' + path, undefined, signal)
    if (!Array.isArray(items)) throw new Error()
    return { items }
  } catch {
    return { items: [], error: 'Could not load ' + path.split('?')[0] + '.' }
  }
}

export const customers = (signal: AbortSignal) => list<Customer>('customers', signal)

export async function loadOperations(customer: number | undefined, signal: AbortSignal) {
  const subscriptions = list<Subscription>('subscriptions', signal).then(result => ({
    ...result, items: result.items.filter(s => s.customer_id === customer),
  }))
  const payments = subscriptions.then(async subs => {
    const groups = await Promise.all(subs.items.map(s => list<Payment>('payments?subscription_id=' + s.id, signal)))
    return {
      items: groups.flatMap(g => g.items).sort((a,b) => Date.parse(b.paid_at) - Date.parse(a.paid_at)),
      error: subs.error || groups.find(g => g.error)?.error,
    }
  })
  const [requests, tasks, approvals, users, plans, bills] = await Promise.all([
    customer == null ? { items: [], error: undefined } : list<CustomerRequest>('requests?customer_id=' + customer, signal),
    list<Task>('tasks', signal), list<Approval>('approvals', signal), list<Reviewer>('users', signal),
    subscriptions, payments,
  ])
  const ids = new Set(requests.items.map(r => r.id))
  function related<T extends Task | Approval>(result: List<T>) {
    return {
      items: result.items.filter(row => ids.has(row.request_id)).sort((a,b) => b.id - a.id),
      error: requests.error || result.error,
    }
  }
  requests.items.sort((a,b) => b.id - a.id)
  return { subscriptions: plans, payments: bills, requests, tasks: related(tasks), approvals: related(approvals), users }
}

export type Operations = Awaited<ReturnType<typeof loadOperations>>
