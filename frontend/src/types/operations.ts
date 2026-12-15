interface RecordBase {
  id: number
  created_at: string
}

export interface Customer extends RecordBase {
  name: string
  email: string
  company_name: string | null
  phone: string | null
  status: string
  updated_at: string
}

export const plans = ['starter', 'pro', 'enterprise'] as const

export interface SubscriptionCreate {
  customer_id: number
  plan: typeof plans[number]
  seats?: number
  ends_at?: string | null
}

export interface Subscription {
  id: number
  customer_id: number
  plan: SubscriptionCreate['plan']
  seats: number
  status: 'active' | 'cancelled' | 'expired'
  started_at: string
  ends_at: string | null
}

export interface PaymentCreate {
  subscription_id: number
  amount: string
  currency?: string
  external_id?: string | null
}

export interface Payment {
  id: number
  subscription_id: number
  amount: string
  currency: string
  external_id: string | null
  status: 'paid' | 'failed' | 'refunded'
  paid_at: string
  fraud_flagged: boolean
}

type Priority = 'low' | 'normal' | 'high' | 'urgent'

export interface CustomerRequest extends RecordBase {
  customer_id: number
  type: 'sales' | 'support' | 'billing' | 'refund' | 'other'
  source: 'email' | 'web' | 'manual' | 'api'
  subject: string
  content: string
  priority: Priority
  status: 'open' | 'in_progress' | 'resolved' | 'closed'
  updated_at: string
}

export interface Task extends RecordBase {
  request_id: number
  title: string
  description: string | null
  assigned_to: number | null
  priority: Priority
  status: 'open' | 'in_progress' | 'done' | 'cancelled'
  due_date: string | null
  updated_at: string
}

export interface Approval extends RecordBase {
  request_id: number
  action_type: string
  payload: Record<string, unknown>
  status: 'pending' | 'approved' | 'rejected'
  reviewed_by: number | null
  review_comment: string | null
  reviewed_at: string | null
}

export interface Reviewer {
  id: number
  name: string
  is_active: boolean
}
