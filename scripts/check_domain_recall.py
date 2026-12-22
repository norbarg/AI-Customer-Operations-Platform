import asyncio

from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.knowledge.search.service import SearchService

QUESTION = "What happens if an urgent security incident affects customer accounts?"


async def main() -> None:
    async with AsyncSessionLocal() as db:
        print("\n=== GLOBAL SEARCH ===")

        global_results = await SearchService.search(
            db=db,
            query=QUESTION,
            limit=settings.rerank_candidate_limit,
            score_threshold=settings.rag_min_score,
            domains=None,
        )

        for result in global_results:
            print(
                result.document_title,
                "|",
                result.knowledge_domain,
                "|",
                round(result.score, 4),
            )

        print("\n=== DOMAIN SEARCH ===")

        domain_results = await SearchService.search(
            db=db,
            query=QUESTION,
            limit=settings.rerank_candidate_limit,
            score_threshold=settings.rag_min_score,
            domains=[
                "security",
                "incident",
            ],
        )

        for result in domain_results:
            print(
                result.document_title,
                "|",
                result.knowledge_domain,
                "|",
                round(result.score, 4),
            )


if __name__ == "__main__":
    asyncio.run(main())
