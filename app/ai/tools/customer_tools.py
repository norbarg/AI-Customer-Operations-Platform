from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import CustomerToolResult
from app.modules.customers.service import CustomerService


async def get_customer(
    db: AsyncSession,
    email: str,
) -> CustomerToolResult:
    customer = await CustomerService.get_customer_by_email(
        db,
        email,
    )

    return CustomerToolResult(
        id=customer.id,
        name=customer.name,
        email=customer.email,
        company_name=customer.company_name,
        phone=customer.phone,
        status=customer.status,
    )
