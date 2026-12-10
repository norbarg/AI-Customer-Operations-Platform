from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    question: str
    messages: list[dict[str, Any]]
    tool_rounds: int

    answer: str

    approval_id: int
    approval_status: str
