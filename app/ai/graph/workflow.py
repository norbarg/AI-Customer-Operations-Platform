from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.ai.graph.nodes import (
    agent_node,
    approval_approved_node,
    approval_pending_node,
    approval_rejected_node,
    recheck_approval_node,
    tools_node,
)
from app.ai.graph.state import AgentState


def route_after_agent(
    state: AgentState,
) -> Literal[
    "tools",
    "end",
]:
    messages = state.get("messages", [])

    if not messages:
        return "end"

    last_message = messages[-1]

    if last_message.get("tool_calls"):
        return "tools"

    return "end"


def route_after_tools(
    state: AgentState,
) -> Literal[
    "approval",
    "agent",
]:
    if state.get("waiting_for_human"):
        return "approval"

    return "agent"


def route_after_approval_check(
    state: AgentState,
) -> Literal[
    "approved",
    "pending",
    "rejected",
]:
    status = state["approval_status"]

    if status == "approved":
        return "approved"

    if status == "rejected":
        return "rejected"

    return "pending"


def build_ai_workflow(
    checkpointer,
):
    builder = StateGraph(AgentState)

    builder.add_node(
        "agent",
        agent_node,
    )

    builder.add_node(
        "tools",
        tools_node,
    )

    builder.add_node(
        "approval_pending",
        approval_pending_node,
    )

    builder.add_node(
        "recheck_approval",
        recheck_approval_node,
    )

    builder.add_node(
        "approval_approved",
        approval_approved_node,
    )

    builder.add_node(
        "approval_rejected",
        approval_rejected_node,
    )

    builder.add_edge(
        START,
        "agent",
    )

    builder.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            "end": END,
        },
    )

    builder.add_conditional_edges(
        "tools",
        route_after_tools,
        {
            "approval": "approval_pending",
            "agent": "agent",
        },
    )

    builder.add_edge(
        "approval_pending",
        "recheck_approval",
    )

    builder.add_conditional_edges(
        "recheck_approval",
        route_after_approval_check,
        {
            "approved": "approval_approved",
            "pending": "approval_pending",
            "rejected": "approval_rejected",
        },
    )

    builder.add_edge(
        "approval_approved",
        "agent",
    )

    builder.add_edge(
        "approval_rejected",
        END,
    )

    return builder.compile(
        checkpointer=checkpointer,
    )
