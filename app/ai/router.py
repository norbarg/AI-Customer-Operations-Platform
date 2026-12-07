from uuid import uuid4

from fastapi import APIRouter, Request
from langgraph.types import Command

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
    request: Request,
) -> AIResponse:
    ai_workflow = request.app.state.ai_workflow
    checkpointer = request.app.state.ai_checkpointer

    if data.thread_id is not None:
        thread_id = data.thread_id

        config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }

        result = await ai_workflow.ainvoke(
            Command(
                resume={
                    "review_completed": True,
                }
            ),
            config=config,
        )

    else:
        thread_id = str(uuid4())

        config = {
            "configurable": {
                "thread_id": thread_id,
            }
        }

        result = await ai_workflow.ainvoke(
            {
                "question": data.question,
                "tool_rounds": 0,
            },
            config=config,
        )

    if "__interrupt__" in result:
        approval_id = result.get("approval_id")

        return AIResponse(
            status="waiting_for_human",
            answer=(f"Approval #{approval_id} is pending human review."),
            thread_id=thread_id,
            approval_id=approval_id,
        )

    response = AIResponse(
        status="completed",
        answer=result["answer"],
        thread_id=thread_id,
        approval_id=result.get("approval_id"),
    )

    await checkpointer.adelete_thread(thread_id)

    return response
