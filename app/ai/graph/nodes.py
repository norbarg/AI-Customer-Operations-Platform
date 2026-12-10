import json

from fastapi import HTTPException

from app.ai.client import openrouter_client
from app.ai.graph.prompts import SYSTEM_PROMPT
from app.ai.graph.state import AgentState
from app.ai.tools.registry import TOOLS, execute_tool
from app.core.config import settings
from app.db.session import AsyncSessionLocal

MAX_TOOL_ROUNDS = 9


async def agent_node(
    state: AgentState,
) -> dict:
    messages = list(state.get("messages", []))

    if not messages:
        question = state.get("question")

        if not question:
            raise RuntimeError("Workflow state is missing question")

        messages.append(
            {
                "role": "user",
                "content": question,
            }
        )

    tool_rounds = state.get("tool_rounds", 0)

    if tool_rounds >= MAX_TOOL_ROUNDS:
        raise RuntimeError("Maximum number of tool calling rounds exceeded")

    response = await openrouter_client.chat.completions.create(
        model=settings.openrouter_chat_model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            *messages,
        ],
        tools=TOOLS,
        tool_choice="auto",
        temperature=0,
    )

    message = response.choices[0].message

    assistant_message = message.model_dump(
        exclude_none=True,
    )

    update: dict = {
        "messages": [
            *messages,
            assistant_message,
        ],
        "tool_rounds": tool_rounds + 1,
    }

    if not message.tool_calls:
        if not message.content:
            raise RuntimeError("LLM returned neither tool calls nor a text response")

        update["answer"] = message.content

    return update


async def tools_node(
    state: AgentState,
) -> dict:
    messages = list(state["messages"])

    last_message = messages[-1]

    tool_calls = last_message.get(
        "tool_calls",
        [],
    )

    tool_messages: list[dict] = []

    approval_id: int | None = None
    approval_status: str | None = None

    async with AsyncSessionLocal() as db:
        for tool_call in tool_calls:
            tool_name = tool_call["function"]["name"]

            raw_arguments = tool_call["function"].get(
                "arguments",
                "{}",
            )

            try:
                arguments = json.loads(raw_arguments)
            except json.JSONDecodeError:
                arguments = {}

            try:
                result = await execute_tool(
                    db=db,
                    tool_name=tool_name,
                    arguments=arguments,
                )

                tool_result = {
                    "success": True,
                    "data": result,
                }

                if tool_name == "create_refund_approval" and isinstance(result, dict):
                    approval_id = result.get("id")
                    approval_status = result.get("status")

            except (
                HTTPException,
                ValueError,
                KeyError,
                TypeError,
            ) as exc:
                error_message = (
                    exc.detail if isinstance(exc, HTTPException) else str(exc)
                )

                tool_result = {
                    "success": False,
                    "error": error_message,
                }

            tool_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": json.dumps(
                        tool_result,
                        default=str,
                    ),
                }
            )

    update: dict = {
        "messages": [
            *messages,
            *tool_messages,
        ],
    }

    if approval_id is not None:
        update["approval_id"] = approval_id

    if approval_status is not None:
        update["approval_status"] = approval_status

    return update
