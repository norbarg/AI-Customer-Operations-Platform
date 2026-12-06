from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.approval_tools import (
    create_refund_approval,
    get_approval,
)
from app.ai.tools.customer_tools import get_customer
from app.ai.tools.knowledge_tools import search_knowledge
from app.ai.tools.payment_tools import (
    get_payments_for_subscription,
)
from app.ai.tools.request_tools import create_request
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
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": (
                "Search internal company policies and knowledge. "
                "Use this tool when the answer depends on company "
                "rules, policies, procedures, eligibility, limits, "
                "support rules, billing rules, refunds, security, "
                "or other internal company knowledge."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A concise search query describing "
                            "the internal company information needed."
                        ),
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_request",
            "description": (
                "Create a customer operations request when a real "
                "customer issue needs to be recorded or processed. "
                "Use this for support, billing, refund, sales, or "
                "other customer-specific cases. For refund requests, "
                "payment_id and refund_amount must also be provided. "
                "Do not create a request for general informational "
                "questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "integer",
                        "description": (
                            "The ID of the customer associated with the request."
                        ),
                    },
                    "request_type": {
                        "type": "string",
                        "enum": [
                            "sales",
                            "support",
                            "billing",
                            "refund",
                            "other",
                        ],
                        "description": ("The type of customer request."),
                    },
                    "subject": {
                        "type": "string",
                        "description": (
                            "A concise title describing the customer issue."
                        ),
                    },
                    "content": {
                        "type": "string",
                        "description": (
                            "A factual description of the customer "
                            "issue and relevant known details."
                        ),
                    },
                    "priority": {
                        "type": "string",
                        "enum": [
                            "low",
                            "normal",
                            "high",
                            "urgent",
                        ],
                        "description": ("The priority of the request."),
                    },
                    "payment_id": {
                        "type": ["integer", "null"],
                        "description": (
                            "The payment associated with the request. "
                            "Required for refund requests."
                        ),
                    },
                    "refund_amount": {
                        "type": ["number", "null"],
                        "description": (
                            "The requested refund amount. Required for refund requests."
                        ),
                    },
                },
                "required": [
                    "customer_id",
                    "request_type",
                    "subject",
                    "content",
                    "priority",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_refund_approval",
            "description": (
                "Create a pending manager approval request for a "
                "customer refund. Use this only when company policy "
                "requires human approval before the refund can proceed. "
                "This tool does not approve or execute the refund."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {
                        "type": "integer",
                        "description": (
                            "The existing refund request ID associated "
                            "with this approval."
                        ),
                    },
                    "customer_id": {
                        "type": "integer",
                        "description": ("The customer requesting the refund."),
                    },
                    "payment_id": {
                        "type": "integer",
                        "description": ("The payment that would be refunded."),
                    },
                    "refund_amount": {
                        "type": "number",
                        "description": ("The requested refund amount."),
                    },
                    "currency": {
                        "type": "string",
                        "description": ("The payment currency, for example USD."),
                    },
                    "reason": {
                        "type": "string",
                        "description": (
                            "The factual reason for requesting the refund."
                        ),
                    },
                },
                "required": [
                    "request_id",
                    "customer_id",
                    "payment_id",
                    "refund_amount",
                    "currency",
                    "reason",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_approval",
            "description": (
                "Get the current status and details of a specific "
                "approval request. Use this to check whether a "
                "human reviewer has approved, rejected, or has not "
                "yet reviewed an action."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "approval_id": {
                        "type": "integer",
                        "description": ("The approval request ID."),
                    },
                },
                "required": ["approval_id"],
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

    if tool_name == "search_knowledge":
        return await search_knowledge(
            db=db,
            query=arguments["query"],
        )

    if tool_name == "create_request":
        payment_id = arguments.get("payment_id")
        refund_amount_raw = arguments.get("refund_amount")

        refund_amount = (
            Decimal(str(refund_amount_raw)) if refund_amount_raw is not None else None
        )

        result = await create_request(
            db=db,
            customer_id=arguments["customer_id"],
            request_type=arguments["request_type"],
            subject=arguments["subject"],
            content=arguments["content"],
            priority=arguments["priority"],
            payment_id=payment_id,
            refund_amount=refund_amount,
        )

        return result.model_dump()

    if tool_name == "create_refund_approval":
        result = await create_refund_approval(
            db=db,
            request_id=arguments["request_id"],
            customer_id=arguments["customer_id"],
            payment_id=arguments["payment_id"],
            refund_amount=Decimal(str(arguments["refund_amount"])),
            currency=arguments["currency"],
            reason=arguments["reason"],
        )

        return result.model_dump()

    if tool_name == "get_approval":
        result = await get_approval(
            db=db,
            approval_id=arguments["approval_id"],
        )

        return result.model_dump()

    raise ValueError(f"Unknown tool: {tool_name}")
