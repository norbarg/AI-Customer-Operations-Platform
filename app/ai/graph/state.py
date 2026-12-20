from typing import Any, Literal, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    messages: list[dict[str, Any]]
    tool_rounds: int

    answer: str

    approval_id: int
    approval_status: str

    customer_email: str | None
    payment_id: int | None

    intent: Literal[
        "informational",
        "action_request",
        "ambiguous",
    ]

    intent_action: Literal[
        "refund",
        "cancel_subscription",
        "create_request",
        "none",
    ]

    intent_confidence: float

    retrieved_knowledge_domains: list[str]
