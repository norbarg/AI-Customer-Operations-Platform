import json
from typing import Literal

from langfuse import get_client, observe
from pydantic import BaseModel

from app.ai.client import openrouter_client
from app.ai.graph.state import AgentState
from app.core.config import settings

langfuse = get_client()


IntentType = Literal[
    "informational",
    "action_request",
    "ambiguous",
]

ActionType = Literal[
    "refund",
    "cancel_subscription",
    "create_request",
    "none",
]


class IntentDecision(BaseModel):
    intent: IntentType
    action: ActionType
    confidence: float


INTENT_TOOL = {
    "type": "function",
    "function": {
        "name": "classify_intent",
        "description": (
            "Classify whether the user is asking for information, "
            "explicitly requesting a state-changing action, or is ambiguous."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "intent": {
                    "type": "string",
                    "enum": [
                        "informational",
                        "action_request",
                        "ambiguous",
                    ],
                },
                "action": {
                    "type": "string",
                    "enum": [
                        "refund",
                        "cancel_subscription",
                        "create_request",
                        "none",
                    ],
                },
                "confidence": {
                    "type": "number",
                    "minimum": 0,
                    "maximum": 1,
                },
            },
            "required": [
                "intent",
                "action",
                "confidence",
            ],
            "additionalProperties": False,
        },
    },
}


INTENT_SYSTEM_PROMPT = """
You classify user intent for a customer operations system.

Return exactly one structured classification.

Definitions:

informational:
The user asks whether something is possible, asks for policy,
eligibility, status, explanation, consequences, or information.
The user is NOT asking the system to actually perform the action.

Examples:
- Can I get a refund?
- Is this payment refundable?
- What is the refund policy?
- Можно ли вернуть деньги?
- Могу ли я отменить подписку?

action_request:
The user clearly asks the system to perform a state-changing action.

Examples:
- Refund this payment.
- Please return my money.
- I want a refund for this payment.
- Верни деньги за этот платеж.
- Оформи возврат.
- Отмени мою подписку.

ambiguous:
The user mentions an action but it is unclear whether they are
asking for information or asking the system to perform it.

Examples:
- I am thinking about refunding this.
- Maybe cancel this subscription.
- Наверное можно это вернуть.
- Думаю отменить подписку.

Be conservative.
If explicit execution intent is not clear, choose ambiguous rather
than action_request.
""".strip()


@observe(
    name="intent-classifier",
    as_type="classifier",
    capture_input=False,
    capture_output=False,
)
async def intent_node(
    state: AgentState,
) -> dict:
    question = state.get("question")

    if not question:
        raise RuntimeError("Workflow state is missing question")

    response = await openrouter_client.chat.completions.create(
        model=settings.openrouter_chat_model,
        messages=[
            {
                "role": "system",
                "content": INTENT_SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        tools=[INTENT_TOOL],
        tool_choice={
            "type": "function",
            "function": {
                "name": "classify_intent",
            },
        },
        temperature=0,
    )

    message = response.choices[0].message

    if not message.tool_calls:
        raise RuntimeError("Intent classifier returned no classification")

    raw_arguments = message.tool_calls[0].function.arguments

    decision = IntentDecision.model_validate(json.loads(raw_arguments))

    langfuse.update_current_span(
        input={
            "question": question,
        },
        output=decision.model_dump(),
    )

    return {
        "intent": decision.intent,
        "intent_action": decision.action,
        "intent_confidence": decision.confidence,
    }
