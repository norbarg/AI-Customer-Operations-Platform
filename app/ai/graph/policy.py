from typing import Literal

ToolRisk = Literal[
    "read",
    "write",
]


READ_TOOLS = {
    "get_customer",
    "get_subscription",
    "get_payments_for_subscription",
    "search_knowledge",
    "get_approval",
}


WRITE_TOOLS = {
    "create_request",
    "create_refund_review_task",
    "create_refund_approval",
    "execute_automatic_refund",
}


def tool_risk(
    tool_name: str,
) -> ToolRisk:
    if tool_name in READ_TOOLS:
        return "read"

    if tool_name in WRITE_TOOLS:
        return "write"

    raise ValueError(f"Tool has no policy classification: {tool_name}")


def is_tool_allowed(
    *,
    tool_name: str,
    intent: str | None,
) -> bool:
    risk = tool_risk(tool_name)

    if risk == "read":
        return True

    return intent == "action_request"
