from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.ai.graph.intent import intent_node
from app.ai.graph.nodes import (
    agent_node,
    tools_node,
)
from app.ai.graph.state import AgentState


def route_after_agent(
    state: AgentState,
) -> Literal["tools", "end"]:
    messages = state.get(
        "messages",
        [],
    )

    if not messages:
        return "end"

    last_message = messages[-1]

    if last_message.get("tool_calls"):
        return "tools"

    return "end"


def build_ai_workflow():
    builder = StateGraph(AgentState)

    builder.add_node(
        "intent",
        intent_node,
    )

    builder.add_node(
        "agent",
        agent_node,
    )

    builder.add_node(
        "tools",
        tools_node,
    )

    builder.add_edge(
        START,
        "intent",
    )

    builder.add_edge(
        "intent",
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

    builder.add_edge(
        "tools",
        "agent",
    )

    return builder.compile()


ai_workflow = build_ai_workflow()
