from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.rag.context_builder import ContextBuilder
from app.ai.rag.reranker import RerankerService
from app.core.config import settings
from app.knowledge.search.service import SearchService


async def search_knowledge(
    db: AsyncSession,
    query: str,
) -> dict:
    search_results = await SearchService.search(
        db=db,
        query=query,
        limit=settings.rerank_candidate_limit,
        score_threshold=settings.rag_min_score,
    )

    search_results = RerankerService.rerank(
        query=query,
        results=search_results,
        limit=settings.rag_search_limit,
    )

    if not search_results:
        return {
            "found": False,
            "context": "",
            "sources": [],
        }

    context, used_results = ContextBuilder.build(search_results)

    if not context or not used_results:
        return {
            "found": False,
            "context": "",
            "sources": [],
        }

    sources = [
        {
            "citation": f"S{index}",
            "chunk_id": result.chunk_id,
            "document_id": result.document_id,
            "document_title": result.document_title,
            "chunk_index": result.chunk_index,
            "relevance_score": result.score,
        }
        for index, result in enumerate(
            used_results,
            start=1,
        )
    ]

    return {
        "found": True,
        "context": context,
        "sources": sources,
    }
