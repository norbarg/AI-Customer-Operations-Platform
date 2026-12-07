from typing import Literal

from pydantic import BaseModel, Field, model_validator


class AIRequest(BaseModel):
    question: str | None = Field(
        default=None,
        min_length=1,
    )
    thread_id: str | None = None

    @model_validator(mode="after")
    def validate_request(self):
        if self.question is None and self.thread_id is None:
            raise ValueError("Either question or thread_id must be provided")

        if self.question is not None and self.thread_id is not None:
            raise ValueError("Provide either question or thread_id, not both")

        return self


class AIResponse(BaseModel):
    status: Literal[
        "completed",
        "waiting_for_human",
    ]

    answer: str
    thread_id: str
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
