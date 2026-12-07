import asyncio

from langgraph.types import Command

from app.ai.graph.workflow import build_approval_workflow
from app.db.session import AsyncSessionLocal
from app.modules.approvals.models import Approval  # noqa: F401
from app.modules.customers.models import Customer  # noqa: F401
from app.modules.payments.models import Payment  # noqa: F401
from app.modules.requests.models import Request  # noqa: F401
from app.modules.subscriptions.models import Subscription  # noqa: F401
from app.modules.tasks.models import Task  # noqa: F401
from app.modules.users.models import User  # noqa: F401


async def main():
    async with AsyncSessionLocal() as db:
        workflow = build_approval_workflow(db)

        config = {
            "configurable": {
                "thread_id": "refund-approval-3",
            }
        }

        result = await workflow.ainvoke(
            {
                "approval_id": 3,
            },
            config=config,
        )

        print("FIRST RUN:")
        print(result)

        result = await workflow.ainvoke(
            Command(
                resume={
                    "review_completed": True,
                }
            ),
            config=config,
        )

        print("RESUMED:")
        print(result)


asyncio.run(main())
