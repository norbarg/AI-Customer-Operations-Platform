import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import openrouter_client
from app.ai.tools.registry import TOOLS, execute_tool
from app.core.config import settings


class ToolCallingService:
    MAX_TOOL_ROUNDS = 5

    @staticmethod
    async def answer(
        db: AsyncSession,
        question: str,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an AI assistant for a SaaS company. "
                    "Use the available tools whenever you need "
                    "customer-specific company data. "
                    "Do not invent customer data. "
                    "If a tool cannot find the requested information, "
                    "say so clearly. "
                    "After receiving the required tool results, "
                    "answer the user directly."
                ),
            },
            {
                "role": "user",
                "content": question,
            },
        ]

        for _ in range(ToolCallingService.MAX_TOOL_ROUNDS):
            response = await openrouter_client.chat.completions.create(
                model=settings.openrouter_chat_model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0,
            )

            message = response.choices[0].message

            if not message.tool_calls:
                if not message.content:
                    raise RuntimeError(
                        "LLM returned neither tool calls nor a text response"
                    )

                return message.content

            messages.append(message.model_dump(exclude_none=True))

            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name

                try:
                    arguments = json.loads(tool_call.function.arguments)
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

                except (ValueError, KeyError, TypeError) as exc:
                    tool_result = {
                        "success": False,
                        "error": str(exc),
                    }
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(
                            tool_result,
                            default=str,
                        ),
                    }
                )

        raise RuntimeError("Maximum number of tool calling rounds exceeded")
