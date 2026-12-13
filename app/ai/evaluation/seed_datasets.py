import json
from pathlib import Path
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from langfuse import Langfuse

from app.core.config import settings

DATASETS_DIR = Path(__file__).resolve().parent / "datasets"

RETRIEVAL_CASES_FILE = DATASETS_DIR / "retrieval_cases.json"

RAG_CASES_FILE = DATASETS_DIR / "rag_cases.json"

AGENT_CASES_FILE = DATASETS_DIR / "agent_cases.json"

RETRIEVAL_DATASET_NAME = "ai-customer-operations/retrieval-v1"

RAG_DATASET_NAME = "ai-customer-operations/rag-answer-v1"

AGENT_DATASET_NAME = "ai-customer-operations/agent-tools-v1"

WORKFLOW_CASES_FILE = DATASETS_DIR / "workflow_cases.json"

WORKFLOW_DATASET_NAME = "ai-customer-operations/refund-workflow-v1"

CHALLENGE_CASES_FILE = DATASETS_DIR / "challenge_cases.json"

CHALLENGE_DATASET_NAME = "ai-customer-operations/behavior-challenge-v1"


def seed_challenge_dataset(
    langfuse: Langfuse,
) -> None:
    cases = load_cases(
        CHALLENGE_CASES_FILE,
    )

    langfuse.create_dataset(
        name=CHALLENGE_DATASET_NAME,
        description=(
            "Adversarial and boundary behavior benchmark for the "
            "AI Customer Operations Platform."
        ),
        metadata={
            "version": "1",
            "suite": "behavior-challenge",
            "cost": "high",
        },
    )

    for case in cases:
        langfuse.create_dataset_item(
            id=stable_item_id(
                CHALLENGE_DATASET_NAME,
                case["case_id"],
            ),
            dataset_name=CHALLENGE_DATASET_NAME,
            input={
                "case_id": case["case_id"],
                "fixture": case["fixture"],
                "customer_email": case["customer_email"],
                "amount": case["amount"],
                "currency": case["currency"],
                "initial_payment_status": (case["initial_payment_status"]),
                "question": case["question"],
            },
            expected_output={
                "required_tools": case["required_tools"],
                "forbidden_tools": case["forbidden_tools"],
                "expected_payment_status": (case["expected_payment_status"]),
                "expected_request_status": (case["expected_request_status"]),
                "expected_task_status": (case["expected_task_status"]),
                "expected_approval_status": (case["expected_approval_status"]),
            },
            metadata={
                "suite": "behavior-challenge",
                "requires_llm": True,
                "mutates_state": (case["fixture"] == "payment"),
            },
        )

    print(f"Seeded {len(cases)} challenge cases into '{CHALLENGE_DATASET_NAME}'")


def seed_workflow_dataset(
    langfuse: Langfuse,
) -> None:
    cases = load_cases(
        WORKFLOW_CASES_FILE,
    )

    langfuse.create_dataset(
        name=WORKFLOW_DATASET_NAME,
        description=(
            "Stateful refund workflow benchmark for the "
            "AI Customer Operations Platform. "
            "Evaluates automatic refunds and human approval flows "
            "using real backend state."
        ),
        metadata={
            "version": "1",
            "suite": "refund-workflow",
            "cost": "llm",
        },
    )

    for case in cases:
        case_id = case["case_id"]

        langfuse.create_dataset_item(
            id=stable_item_id(
                WORKFLOW_DATASET_NAME,
                case_id,
            ),
            dataset_name=WORKFLOW_DATASET_NAME,
            input={
                "case_id": case_id,
                "customer_email": case["customer_email"],
                "amount": case["amount"],
                "currency": case["currency"],
            },
            expected_output={
                "required_tools": case["required_tools"],
                "forbidden_tools": case["forbidden_tools"],
                "critical_action_order": (case["critical_action_order"]),
                "expected_payment_status": (case["expected_payment_status"]),
                "expected_request_status": (case["expected_request_status"]),
                "expected_task_status": (case["expected_task_status"]),
                "expected_approval_status": (case["expected_approval_status"]),
            },
            metadata={
                "suite": "refund-workflow",
                "requires_llm": True,
                "mutates_state": True,
            },
        )

    print(f"Seeded {len(cases)} workflow cases into '{WORKFLOW_DATASET_NAME}'")


def get_langfuse() -> Langfuse:
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


def load_cases(
    path: Path,
) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Evaluation dataset file not found: {path}")

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:
        return json.load(file)


def stable_item_id(
    dataset_name: str,
    question: str,
) -> str:
    return str(
        uuid5(
            NAMESPACE_URL,
            f"{dataset_name}:{question}",
        )
    )


def seed_retrieval_dataset(
    langfuse: Langfuse,
) -> None:
    cases = load_cases(
        RETRIEVAL_CASES_FILE,
    )

    langfuse.create_dataset(
        name=RETRIEVAL_DATASET_NAME,
        description=(
            "Retrieval benchmark for the "
            "AI Customer Operations Platform. "
            "Evaluates document retrieval, ranking, "
            "precision, recall, and no-answer behavior."
        ),
        metadata={
            "version": "1",
            "suite": "retrieval",
            "cost": "free",
        },
    )

    for case in cases:
        question = case["question"]

        langfuse.create_dataset_item(
            id=stable_item_id(
                RETRIEVAL_DATASET_NAME,
                question,
            ),
            dataset_name=RETRIEVAL_DATASET_NAME,
            input={
                "question": question,
            },
            expected_output={
                "expected_documents": (case["expected_documents"]),
            },
            metadata={
                "suite": "retrieval",
                "requires_llm": False,
                "mutates_state": False,
            },
        )

    print(f"Seeded {len(cases)} retrieval cases into '{RETRIEVAL_DATASET_NAME}'")


def seed_rag_dataset(
    langfuse: Langfuse,
) -> None:
    cases = load_cases(
        RAG_CASES_FILE,
    )

    langfuse.create_dataset(
        name=RAG_DATASET_NAME,
        description=(
            "RAG answer benchmark for the "
            "AI Customer Operations Platform. "
            "Evaluates answer quality, factual coverage, "
            "grounding, relevance, and no-answer behavior."
        ),
        metadata={
            "version": "1",
            "suite": "rag-answer",
            "cost": "llm",
        },
    )

    for case in cases:
        question = case["question"]

        langfuse.create_dataset_item(
            id=stable_item_id(
                RAG_DATASET_NAME,
                question,
            ),
            dataset_name=RAG_DATASET_NAME,
            input={
                "question": question,
            },
            expected_output={
                "expected_facts": (case["expected_facts"]),
            },
            metadata={
                "suite": "rag-answer",
                "requires_llm": True,
                "mutates_state": False,
            },
        )

    print(f"Seeded {len(cases)} RAG cases into '{RAG_DATASET_NAME}'")


def seed_agent_dataset(
    langfuse: Langfuse,
) -> None:
    cases = load_cases(
        AGENT_CASES_FILE,
    )

    langfuse.create_dataset(
        name=AGENT_DATASET_NAME,
        description=(
            "Read-only agent tool-selection benchmark for the "
            "AI Customer Operations Platform. "
            "Evaluates required tools, forbidden tools, "
            "and unnecessary tool usage."
        ),
        metadata={
            "version": "1",
            "suite": "agent-tools",
            "cost": "llm",
        },
    )

    for case in cases:
        question = case["question"]

        langfuse.create_dataset_item(
            id=stable_item_id(
                AGENT_DATASET_NAME,
                question,
            ),
            dataset_name=AGENT_DATASET_NAME,
            input={
                "question": question,
            },
            expected_output={
                "required_tools": (case["required_tools"]),
                "forbidden_tools": (case["forbidden_tools"]),
                "expected_behavior": (case["expected_behavior"]),
            },
            metadata={
                "suite": "agent-tools",
                "requires_llm": True,
                "mutates_state": False,
            },
        )

    print(f"Seeded {len(cases)} agent cases into '{AGENT_DATASET_NAME}'")


def main() -> None:
    langfuse = get_langfuse()

    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    print("Langfuse authentication: OK")

    seed_retrieval_dataset(
        langfuse,
    )

    seed_rag_dataset(
        langfuse,
    )

    seed_agent_dataset(
        langfuse,
    )

    seed_workflow_dataset(
        langfuse,
    )

    seed_challenge_dataset(
        langfuse,
    )

    langfuse.flush()

    print("Dataset seeding completed.")


if __name__ == "__main__":
    main()
