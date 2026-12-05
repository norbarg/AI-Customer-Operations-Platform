from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import RequestToolResult
from app.modules.requests.schemas import (
    RequestCreate,
    RequestPriority,
    RequestSource,
    RequestType,
)
from app.modules.requests.service import RequestService


async def create_request(
    db: AsyncSession,
    customer_id: int,
    request_type: str,
    subject: str,
    content: str,
    priority: str = "normal",
) -> RequestToolResult:
    data = RequestCreate(
        customer_id=customer_id,
        type=RequestType(request_type),
        source=RequestSource.api,
        subject=subject,
        content=content,
        priority=RequestPriority(priority),
    )

    request = await RequestService.create_request(
        db,
        data,
    )

    return RequestToolResult(
        id=request.id,
        customer_id=request.customer_id,
        type=request.type,
        source=request.source,
        subject=request.subject,
        content=request.content,
        status=request.status,
        priority=request.priority,
        created_at=request.created_at,
    )
