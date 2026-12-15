import type { AIRequest, AIResponse } from '../types/ai'
import { request } from './client'

export function askAI(payload: AIRequest) {
  return request<AIResponse>('/ai/answer', payload)
}
