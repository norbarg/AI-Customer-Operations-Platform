from fastapi import APIRouter

from app.ai.graph.workflow import ai_workflow
from app.ai.schemas import AIRequest, AIResponse

router = APIRouter(
    prefix="/ai",
    tags=["AI"],
)


@router.post(
    "/answer",
    response_model=AIResponse,
)
async def answer(
    data: AIRequest,
) -> AIResponse:
    result = await ai_workflow.ainvoke(
        {
            "question": data.question,
            "tool_rounds": 0,
        }
    )

    approval_status = result.get("approval_status")

    if approval_status == "pending":
        return AIResponse(
            status="approval_required",
            answer=result["answer"],
            approval_id=result.get("approval_id"),
        )

    return AIResponse(
        status="completed",
        answer=result["answer"],
        approval_id=result.get("approval_id"),
    )
