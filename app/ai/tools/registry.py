from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.approval_tools import (
    create_refund_approval,
    get_approval,
)
from app.ai.tools.customer_tools import get_customer
from app.ai.tools.definitions import TOOLS
from app.ai.tools.knowledge_tools import (
    search_knowledge,
)
from app.ai.tools.payment_tools import (
    get_payments_for_subscription,
)
from app.ai.tools.refund_tools import (
    execute_automatic_refund,
)
from app.ai.tools.request_tools import (
    create_request,
)
from app.ai.tools.subscription_tools import (
    get_subscription,
)
from app.ai.tools.task_tools import (
    create_refund_review_task,
)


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
            domains=arguments.get("domains"),
        )

    if tool_name == "create_request":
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
            payment_id=arguments.get("payment_id"),
            refund_amount=refund_amount,
        )

        return result.model_dump()

    if tool_name == "create_refund_review_task":
        result = await create_refund_review_task(
            db=db,
            request_id=arguments["request_id"],
            customer_name=arguments["customer_name"],
            customer_email=arguments["customer_email"],
            payment_id=arguments["payment_id"],
            refund_amount=Decimal(str(arguments["refund_amount"])),
            currency=arguments["currency"],
            reason=arguments["reason"],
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

    if tool_name == "execute_automatic_refund":
        result = await execute_automatic_refund(
            db=db,
            request_id=arguments["request_id"],
            payment_id=arguments["payment_id"],
            refund_amount=Decimal(str(arguments["refund_amount"])),
        )

        return result.model_dump()

    raise ValueError(f"Unknown tool: {tool_name}")


__all__ = [
    "TOOLS",
    "execute_tool",
]
