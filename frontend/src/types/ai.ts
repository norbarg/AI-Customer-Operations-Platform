export interface AIRequest {
    question: string;
    customer_email?: string | null;
    payment_id?: number | null;
}

export interface AIResponse {
    status: 'completed' | 'approval_required';
    answer: string;
    approval_id: number | null;
}
