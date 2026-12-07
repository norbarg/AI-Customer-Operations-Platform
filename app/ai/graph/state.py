from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    question: str

    messages: list[dict[str, Any]]

    tool_rounds: int

    answer: str
    error: str

    approval_id: int
    approval_status: str
    approval_allowed: bool
    approval_reason: str

    waiting_for_human: bool

    metadata: dict[str, Any]
