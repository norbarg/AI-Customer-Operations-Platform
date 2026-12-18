from fastapi import APIRouter
from langfuse import get_client, observe, propagate_attributes

from app.ai.graph.workflow import ai_workflow
from app.ai.schemas import AIRequest, AIResponse

router = APIRouter(
    prefix="/ai",
    tags=["AI"],
)

langfuse = get_client()


@router.post(
    "/answer",
    response_model=AIResponse,
)
@observe(
    name="ai-answer",
    as_type="agent",
    capture_input=False,
    capture_output=False,
)
async def answer(
    data: AIRequest,
) -> AIResponse:
    with propagate_attributes(
        trace_name="ai-answer",
        tags=[
            "ai",
            "langgraph",
            "customer-operations",
        ],
        metadata={
            "endpoint": "/ai/answer",
            "workflow": "customer-operations",
        },
    ):
        langfuse.update_current_span(
            input={
                "question": data.question,
                "customer_email": data.customer_email,
                "payment_id": data.payment_id,
            }
        )

        result = await ai_workflow.ainvoke(
            {
                "question": data.question,
                "customer_email": data.customer_email,
                "payment_id": data.payment_id,
                "tool_rounds": 0,
            }
        )

        approval_status = result.get("approval_status")

        if approval_status == "pending":
            response = AIResponse(
                status="approval_required",
                answer=result["answer"],
                approval_id=result.get("approval_id"),
            )

            langfuse.update_current_span(
                output=response.model_dump(),
                metadata={
                    "workflow_result": ("approval_required"),
                    "approval_id": result.get("approval_id"),
                },
            )

            return response

        response = AIResponse(
            status="completed",
            answer=result["answer"],
            approval_id=result.get("approval_id"),
        )

        langfuse.update_current_span(
            output=response.model_dump(),
            metadata={
                "workflow_result": "completed",
                "approval_id": result.get("approval_id"),
            },
        )

        return response
