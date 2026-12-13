from langfuse import Evaluation, Langfuse

from app.ai.evaluation.evaluators.judge import (
    LLMJudge,
)
from app.ai.evaluation.evaluators.semantic import (
    SemanticEvaluator,
)
from app.ai.rag.service import RAGService
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.knowledge.documents.chunks.chunk_repository import (
    DocumentChunkRepository,
)

DATASET_NAME = "ai-customer-operations/rag-answer-v1"

EXPERIMENT_NAME = "rag-answer-smoke"
RUN_NAME = "baseline-v1"

SEMANTIC_THRESHOLD = 0.45


SMOKE_QUESTIONS = {
    "Can I get an automatic refund for $50?",
    "What happens if I request a refund above 100 USD?",
    "What happens after a confirmed account takeover?",
    "Does the company provide free lunch to employees?",
}


def get_langfuse() -> Langfuse:
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


async def rag_task(
    *,
    item,
    **kwargs,
) -> dict:
    question = item.input["question"]

    async with AsyncSessionLocal() as db:
        response = await RAGService.answer(
            db=db,
            question=question,
        )

        chunk_ids = [source.chunk_id for source in response.sources]

        if chunk_ids:
            chunks = await DocumentChunkRepository.get_by_ids(
                db=db,
                chunk_ids=chunk_ids,
            )

            context = "\n\n---\n\n".join(chunk.content for chunk in chunks)
        else:
            context = ""

    return {
        "question": question,
        "answer": response.answer,
        "context": context,
        "sources": [
            {
                "citation": source.citation,
                "chunk_id": source.chunk_id,
                "document_id": source.document_id,
                "document_title": (source.document_title),
                "chunk_index": (source.chunk_index),
                "relevance_score": (source.relevance_score),
            }
            for source in response.sources
        ],
    }


async def rag_evaluator(
    *,
    input,
    output,
    expected_output,
    **kwargs,
) -> list[Evaluation]:
    question = input["question"]

    answer = output["answer"]
    context = output["context"]
    sources = output["sources"]

    expected_facts = expected_output["expected_facts"]

    evaluations: list[Evaluation] = []

    # ---------------------------------------------------------
    # NO-ANSWER CASE
    #
    # This is deterministic and costs zero LLM calls.
    # ---------------------------------------------------------

    if not expected_facts:
        passed = len(sources) == 0

        evaluations.append(
            Evaluation(
                name="no_answer_accuracy",
                value=(1.0 if passed else 0.0),
                comment=(
                    "Correctly returned no sources for an unanswerable question."
                    if passed
                    else ("Expected no relevant sources, but retrieval returned some.")
                ),
            )
        )

        return evaluations

    # ---------------------------------------------------------
    # CITATION / SOURCE PRESENCE
    #
    # Deterministic, no judge.
    # ---------------------------------------------------------

    has_sources = len(sources) > 0

    evaluations.append(
        Evaluation(
            name="citation_accuracy",
            value=(1.0 if has_sources else 0.0),
            comment=(
                f"Returned {len(sources)} source(s)."
                if has_sources
                else ("Answerable question returned without sources.")
            ),
        )
    )

    # ---------------------------------------------------------
    # SEMANTIC FACT RECALL
    #
    # Local SentenceTransformer.
    # Zero OpenRouter calls.
    # ---------------------------------------------------------

    matched_facts = 0

    semantic_details = []

    for fact in expected_facts:
        match = SemanticEvaluator.find_best_match(
            expected_fact=fact,
            answer=answer,
        )

        matched = match.score >= SEMANTIC_THRESHOLD

        if matched:
            matched_facts += 1

        semantic_details.append(
            {
                "expected_fact": fact,
                "matched": matched,
                "score": round(
                    match.score,
                    4,
                ),
                "best_match": (match.sentence),
            }
        )

    semantic_fact_recall = matched_facts / len(expected_facts)

    evaluations.append(
        Evaluation(
            name="semantic_fact_recall",
            value=semantic_fact_recall,
            comment=(
                f"Matched {matched_facts} of {len(expected_facts)} expected facts."
            ),
            metadata={
                "threshold": (SEMANTIC_THRESHOLD),
                "matches": semantic_details,
            },
        )
    )

    # ---------------------------------------------------------
    # LLM JUDGE
    #
    # This is the expensive part.
    # One additional OpenRouter request.
    #
    # We intentionally skip it for no-answer cases.
    # ---------------------------------------------------------

    judge = await LLMJudge.evaluate(
        question=question,
        answer=answer,
        context=context,
        expected_facts=expected_facts,
    )

    evaluations.extend(
        [
            Evaluation(
                name="judge_correctness",
                value=float(judge.correctness),
                comment=judge.reason,
            ),
            Evaluation(
                name="judge_completeness",
                value=float(judge.completeness),
                comment=judge.reason,
                metadata={
                    "missing_facts": (judge.missing_facts),
                },
            ),
            Evaluation(
                name="judge_groundedness",
                value=float(judge.groundedness),
                comment=judge.reason,
                metadata={
                    "unsupported_claims": (judge.unsupported_claims),
                },
            ),
            Evaluation(
                name="judge_relevance",
                value=float(judge.relevance),
                comment=judge.reason,
            ),
        ]
    )

    return evaluations


def main() -> None:
    langfuse = get_langfuse()

    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    print("Langfuse authentication: OK")

    dataset = langfuse.get_dataset(DATASET_NAME)

    smoke_items = [
        item for item in dataset.items if item.input["question"] in SMOKE_QUESTIONS
    ]

    if len(smoke_items) != len(SMOKE_QUESTIONS):
        found_questions = {item.input["question"] for item in smoke_items}

        missing_questions = SMOKE_QUESTIONS - found_questions

        raise RuntimeError(
            "Some smoke cases are missing "
            f"from the dataset: "
            f"{sorted(missing_questions)}"
        )

    print(f"Running {len(smoke_items)} RAG smoke cases...")

    print(
        "Expected OpenRouter usage: "
        "approximately 7 requests "
        "(4 RAG answers + 3 judge calls)."
    )

    result = langfuse.run_experiment(
        name=EXPERIMENT_NAME,
        run_name=RUN_NAME,
        description=(
            "Small RAG answer-quality smoke suite. "
            "Four representative cases with local "
            "semantic evaluation and LLM-as-a-Judge "
            "for answerable cases."
        ),
        data=smoke_items,
        task=rag_task,
        evaluators=[
            rag_evaluator,
        ],
        max_concurrency=1,
        metadata={
            "version": "baseline-v1",
            "suite": "rag-smoke",
            "expected_openrouter_requests": "7",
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
