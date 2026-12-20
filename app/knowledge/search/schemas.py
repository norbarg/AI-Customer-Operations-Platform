from pydantic import BaseModel, Field

from app.knowledge.documents.schemas import (
    KnowledgeDomain,
)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)

    domains: list[KnowledgeDomain] | None = None

    limit: int = Field(
        default=5,
        ge=1,
        le=20,
    )

    score_threshold: float = Field(
        default=0.25,
        ge=0,
        le=1,
    )


class SearchResult(BaseModel):
    chunk_id: int
    document_id: int
    document_title: str
    knowledge_domain: str
    chunk_index: int
    content: str
    score: float


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
