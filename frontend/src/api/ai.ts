import type { AIRequest, AIResponse } from '../types/ai'
import type { Customer, Payment } from '../types/operations'
import { request } from './client'

export function askAI(question: string, customer?: Customer, payment?: Payment) {
  const payload: AIRequest = {
    question,
    customer_email: customer?.email ?? null,
    payment_id: customer ? payment?.id ?? null : null,
  }
  return request<AIResponse>('/ai/answer', payload)
}
