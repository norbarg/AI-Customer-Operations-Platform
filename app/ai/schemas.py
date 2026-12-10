from typing import Literal

from pydantic import BaseModel, Field


class AIRequest(BaseModel):
    question: str = Field(min_length=1)


class AIResponse(BaseModel):
    status: Literal[
        "completed",
        "approval_required",
    ]
    answer: str
    approval_id: int | None = None


class RAGSource(BaseModel):
    citation: str
    chunk_id: int
    document_id: int
    document_title: str
    chunk_index: int
    relevance_score: float


class RAGResponse(BaseModel):
    question: str
    answer: str
    sources: list[RAGSource]
