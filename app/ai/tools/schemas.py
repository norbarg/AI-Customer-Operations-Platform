from pydantic import BaseModel


class CustomerToolResult(BaseModel):
    id: int
    name: str
    email: str
    company_name: str | None = None
    phone: str | None = None
    status: str
