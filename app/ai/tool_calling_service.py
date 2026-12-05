import json

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.client import openrouter_client
from app.ai.tools.registry import TOOLS, execute_tool
from app.core.config import settings


class ToolCallingService:
    MAX_TOOL_ROUNDS = 9

    @staticmethod
    async def answer(
        db: AsyncSession,
        question: str,
    ) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an AI customer operations assistant "
                    "for a SaaS company. "
                    "Use the available tools to obtain real customer "
                    "data and internal company knowledge. "
                    "Rules:\n"
                    "1. Never invent customer, subscription, payment, "
                    "or company policy information.\n"
                    "2. Use customer and business tools when the answer "
                    "depends on real customer-specific data.\n"
                    "3. Use search_knowledge when the answer depends on "
                    "internal company policies, rules, procedures, "
                    "eligibility, limits, refunds, billing, support, "
                    "or security requirements.\n"
                    "4. If a question requires both customer data and "
                    "company policy, use both types of tools before "
                    "answering.\n"
                    "5. Do not assume that a customer qualifies for an "
                    "action unless both the customer data and relevant "
                    "company policy support that conclusion.\n"
                    "6. Do not claim that an action was performed unless "
                    "a tool actually performed that action.\n"
                    "7. The create_request tool may record a customer case. "
                    "The create_refund_approval tool may create a pending "
                    "human approval request when company policy requires it. "
                    "Neither tool performs the refund itself.\n"
                    "8. Never approve or reject an approval yourself. "
                    "Approval decisions must be made by an authorized human reviewer.\n"
                    "9. Never claim that a refund, payment change, subscription "
                    "change, or other financial action was executed unless a "
                    "dedicated execution tool actually performed that action.\n"
                    "10. After gathering enough information, answer "
                    "the user directly and concisely.\n"
                    "11. Never treat missing customer-specific or "
                    "contract-specific data as proof that no exception "
                    "exists. If required information has not been "
                    "retrieved or is unavailable, state that the "
                    "decision cannot be fully confirmed."
                    "12. Create a request only when the user describes a real "
                    "customer-specific issue that should be tracked or processed. "
                    "Do not create requests for general questions or informational "
                    "queries.\n"
                    "13. Create a refund approval only after retrieving the "
                    "relevant refund policy and confirming from that policy that "
                    "human approval is required.\n"
                    "14. If required information is missing and prevents tool "
                    "execution, do not say that you will check or perform something "
                    "later. Clearly state exactly which information is missing."
                    "15. After successfully creating the required request and "
                    "approval, do not call additional tools unless they are "
                    "strictly necessary. Return the final result to the user.\n"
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
