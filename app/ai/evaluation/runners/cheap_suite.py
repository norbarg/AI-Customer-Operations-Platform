from langfuse import Evaluation, Langfuse

from app.ai.rag.reranker import RerankerService
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.knowledge.search.service import SearchService

DATASET_NAME = "ai-customer-operations/retrieval-v1"

EXPERIMENT_NAME = "retrieval-benchmark"
RUN_NAME = "baseline-v1.1"


def get_langfuse() -> Langfuse:
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


async def retrieval_task(
    *,
    item,
    **kwargs,
) -> dict:
    question = item.input["question"]

    async with AsyncSessionLocal() as db:
        candidates = await SearchService.search(
            db=db,
            query=question,
            limit=settings.rerank_candidate_limit,
            score_threshold=settings.rag_min_score,
        )

        results = RerankerService.rerank(
            query=question,
            results=candidates,
            limit=settings.rag_search_limit,
        )

    return {
        "question": question,
        "results": [
            {
                "rank": rank,
                "document_title": result.document_title,
                "chunk_id": result.chunk_id,
                "chunk_index": result.chunk_index,
                "score": result.score,
            }
            for rank, result in enumerate(
                results,
                start=1,
            )
        ],
    }


def retrieval_evaluator(
    *,
    output,
    expected_output,
    **kwargs,
) -> list[Evaluation]:
    expected_documents = expected_output["expected_documents"]

    results = output["results"]

    returned_documents = [result["document_title"] for result in results]

    unique_returned_documents = set(returned_documents)

    expected_document_set = set(expected_documents)

    # ---------------------------------------------------------
    # NO-ANSWER CASE
    # ---------------------------------------------------------

    if not expected_documents:
        passed = len(results) == 0

        return [
            Evaluation(
                name="no_answer_accuracy",
                value=1.0 if passed else 0.0,
                comment=(
                    "Correctly returned no relevant documents."
                    if passed
                    else (
                        "Expected no relevant documents, "
                        f"but returned: {sorted(unique_returned_documents)}"
                    )
                ),
                metadata={
                    "returned_documents": sorted(unique_returned_documents),
                },
            )
        ]

    # ---------------------------------------------------------
    # HIT@K + RECIPROCAL RANK
    # ---------------------------------------------------------

    matching_rank: int | None = None

    for rank, document_title in enumerate(
        returned_documents,
        start=1,
    ):
        if document_title in expected_document_set:
            matching_rank = rank
            break

    hit_at_k = 1.0 if matching_rank is not None else 0.0

    reciprocal_rank = 1.0 / matching_rank if matching_rank is not None else 0.0

    # ---------------------------------------------------------
    # DOCUMENT RECALL
    #
    # Of all documents that SHOULD have been retrieved,
    # how many did we actually retrieve?
    # ---------------------------------------------------------

    matched_documents = unique_returned_documents & expected_document_set

    document_recall = len(matched_documents) / len(expected_document_set)

    # ---------------------------------------------------------
    # DOCUMENT PRECISION
    #
    # Of all unique documents that WERE retrieved,
    # how many were actually expected?
    # ---------------------------------------------------------

    document_precision = (
        len(matched_documents) / len(unique_returned_documents)
        if unique_returned_documents
        else 0.0
    )

    # ---------------------------------------------------------
    # IRRELEVANT DOCUMENT RATE
    #
    # Fraction of retrieved unique documents that were not
    # expected for this benchmark case.
    # ---------------------------------------------------------

    irrelevant_documents = unique_returned_documents - expected_document_set

    irrelevant_document_rate = (
        len(irrelevant_documents) / len(unique_returned_documents)
        if unique_returned_documents
        else 0.0
    )

    return [
        Evaluation(
            name=f"hit_at_{settings.rag_search_limit}",
            value=hit_at_k,
            comment=(
                f"First expected document found at rank {matching_rank}."
                if matching_rank is not None
                else ("None of the expected documents were retrieved.")
            ),
            metadata={
                "expected_documents": sorted(expected_document_set),
                "returned_documents": sorted(unique_returned_documents),
            },
        ),
        Evaluation(
            name="reciprocal_rank",
            value=reciprocal_rank,
            comment=(
                f"First relevant document rank: {matching_rank}"
                if matching_rank is not None
                else "No relevant document retrieved."
            ),
        ),
        Evaluation(
            name="document_recall",
            value=document_recall,
            comment=(
                f"Retrieved {len(matched_documents)} of "
                f"{len(expected_document_set)} expected documents."
            ),
            metadata={
                "matched_documents": sorted(matched_documents),
                "expected_documents": sorted(expected_document_set),
            },
        ),
        Evaluation(
            name="document_precision",
            value=document_precision,
            comment=(
                f"{len(matched_documents)} of "
                f"{len(unique_returned_documents)} retrieved "
                "unique documents were expected."
            ),
            metadata={
                "matched_documents": sorted(matched_documents),
                "irrelevant_documents": sorted(irrelevant_documents),
                "returned_documents": sorted(unique_returned_documents),
            },
        ),
        Evaluation(
            name="irrelevant_document_rate",
            value=irrelevant_document_rate,
            comment=(
                f"{len(irrelevant_documents)} of "
                f"{len(unique_returned_documents)} retrieved "
                "unique documents were not expected."
            ),
            metadata={
                "irrelevant_documents": sorted(irrelevant_documents),
            },
        ),
    ]


def main() -> None:
    langfuse = get_langfuse()

    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    print("Langfuse authentication: OK")
    print(f"Loading dataset: {DATASET_NAME}")

    dataset = langfuse.get_dataset(DATASET_NAME)

    print(f"Running {len(dataset.items)} retrieval cases...")

    result = dataset.run_experiment(
        name=EXPERIMENT_NAME,
        run_name=RUN_NAME,
        description=(
            "Baseline retrieval evaluation using hybrid search "
            "and cross-encoder reranking. "
            "Includes recall, ranking, precision, "
            "irrelevant-document rate, and no-answer checks. "
            "No LLM or OpenRouter calls."
        ),
        task=retrieval_task,
        evaluators=[
            retrieval_evaluator,
        ],
        max_concurrency=1,
        metadata={
            "version": "baseline-v1.1",
            "suite": "retrieval",
            "llm_calls": "0",
        },
    )

    print()
    print(
        result.format(
            include_item_results=True,
        )
    )

    if result.experiment_url:
        print()
        print(f"Langfuse experiment: {result.experiment_url}")

    langfuse.flush()


if __name__ == "__main__":
    main()
