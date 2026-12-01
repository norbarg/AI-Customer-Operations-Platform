from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.customer_tools import get_customer
from app.ai.tools.payment_tools import (
    get_payments_for_subscription,
)
from app.ai.tools.subscription_tools import (
    get_subscription,
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": (
                "Find a specific customer by their email address. "
                "Use this tool when customer-specific information "
                "is needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string",
                        "description": ("The customer's email address."),
                    },
                },
                "required": ["email"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_subscription",
            "description": (
                "Get the subscription of a specific customer using the customer's ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "integer",
                        "description": (
                            "The ID of the customer whose "
                            "subscription should be retrieved."
                        ),
                    },
                },
                "required": ["customer_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_payments_for_subscription",
            "description": (
                "Get the payment history for a specific "
                "customer subscription. Use this tool when "
                "investigating billing, payment, duplicate "
                "charge, or refund-related issues."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "subscription_id": {
                        "type": "integer",
                        "description": (
                            "The subscription ID whose payment "
                            "history should be retrieved."
                        ),
                    },
                },
                "required": ["subscription_id"],
                "additionalProperties": False,
            },
        },
    },
]


async def execute_tool(
    db: AsyncSession,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any] | list[dict[str, Any]]:
    if tool_name == "get_customer":
        result = await get_customer(
            db=db,
            email=arguments["email"],
        )

        return result.model_dump()

    if tool_name == "get_subscription":
        result = await get_subscription(
            db=db,
            customer_id=arguments["customer_id"],
        )

        return result.model_dump()

    if tool_name == "get_payments_for_subscription":
        results = await get_payments_for_subscription(
            db=db,
            subscription_id=arguments["subscription_id"],
        )

        return [result.model_dump() for result in results]

    raise ValueError(f"Unknown tool: {tool_name}")
