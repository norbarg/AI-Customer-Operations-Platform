from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.customer_tools import get_customer

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": (
                "Find a customer by their email address. "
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
]


async def execute_tool(
    db: AsyncSession,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    if tool_name == "get_customer":
        result = await get_customer(
            db=db,
            email=arguments["email"],
        )

        return result.model_dump()

    raise ValueError(f"Unknown tool: {tool_name}")
