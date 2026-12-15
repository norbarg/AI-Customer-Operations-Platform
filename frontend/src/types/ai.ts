export interface AIRequest {
    question: string;
}

export interface AIResponse {
    status: 'completed' | 'approval_required';
    answer: string;
    approval_id: number | null;
}
