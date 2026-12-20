import json

from fastapi import HTTPException
from langfuse import get_client, observe

from app.ai.client import openrouter_client
from app.ai.graph.policy import is_tool_allowed
from app.ai.graph.prompts import SYSTEM_PROMPT
from app.ai.graph.state import AgentState
from app.ai.tools.registry import TOOLS, execute_tool
from app.core.config import settings
from app.db.session import AsyncSessionLocal

MAX_TOOL_ROUNDS = 9

langfuse = get_client()


def build_ui_context(
    state: AgentState,
) -> str | None:
    context: list[str] = []

    customer_email = state.get("customer_email")
    payment_id = state.get("payment_id")

    if customer_email:
        context.append(f"Selected customer email: {customer_email}")

    if payment_id is not None:
        context.append(f"Selected payment ID: {payment_id}")

    if not context:
        return None

    return (
        "Trusted UI context for the current request:\n" + "\n".join(context) + "\n\n"
        "Use this context when it is relevant to the user's request. "
        "Do not ask the user to repeat customer or payment identifiers "
        "that are already provided here. "
        "The UI context identifies the selected records, but business "
        "facts and action eligibility must still be verified using tools."
    )


def get_retrieved_domains_context(
    state: AgentState,
) -> str | None:
    domains = state.get(
        "retrieved_knowledge_domains",
        [],
    )

    if not domains:
        return None

    formatted_domains = ", ".join(sorted(domains))

    return (
        "Company knowledge has already been successfully retrieved "
        "for these domains in the current workflow:\n"
        f"{formatted_domains}\n\n"
        "Reuse the existing search results already present in the "
        "conversation. Do not call search_knowledge again solely for "
        "domains that have already been retrieved. "
        "If additional company knowledge is genuinely required from "
        "a different domain, request only that new domain."
    )


def extract_retrieved_domains(
    result: dict,
) -> set[str]:
    if not result.get("found"):
        return set()

    sources = result.get(
        "sources",
        [],
    )

    domains: set[str] = set()

    for source in sources:
        domain = source.get("knowledge_domain")

        if domain:
            domains.add(str(domain))

    return domains


@observe(
    name="langgraph-agent",
    as_type="agent",
    capture_input=False,
    capture_output=False,
)
async def agent_node(
    state: AgentState,
) -> dict:
    messages = list(
        state.get(
            "messages",
            [],
        )
    )

    if not messages:
        question = state.get("question")

        if not question:
            raise RuntimeError("Workflow state is missing question")

        messages.append(
            {
                "role": "user",
                "content": question,
            }
        )

    tool_rounds = state.get(
        "tool_rounds",
        0,
    )

    if tool_rounds >= MAX_TOOL_ROUNDS:
        raise RuntimeError("Maximum number of tool calling rounds exceeded")

    ui_context = build_ui_context(state)

    retrieved_domains_context = get_retrieved_domains_context(state)

    intent = state.get("intent")

    intent_action = state.get("intent_action")

    intent_confidence = state.get("intent_confidence")

    retrieved_knowledge_domains = state.get(
        "retrieved_knowledge_domains",
        [],
    )

    llm_messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
    ]

    if ui_context:
        llm_messages.append(
            {
                "role": "system",
                "content": ui_context,
            }
        )

    llm_messages.append(
        {
            "role": "system",
            "content": (
                "The current user request was classified "
                "by the policy layer as:\n"
                f"intent={intent}\n"
                f"action={intent_action}\n"
                f"confidence={intent_confidence}\n\n"
                "Follow this classification when deciding "
                "whether to request state-changing tools. "
                "If intent is informational, do not request "
                "state-changing tools. "
                "If intent is ambiguous, explain what can "
                "be done and ask the user for explicit "
                "confirmation before requesting a "
                "state-changing tool. "
                "If intent is action_request, you may "
                "request state-changing tools when all "
                "other business and policy requirements "
                "are satisfied."
            ),
        }
    )

    if retrieved_domains_context:
        llm_messages.append(
            {
                "role": "system",
                "content": (retrieved_domains_context),
            }
        )

    llm_messages.extend(messages)

    langfuse.update_current_span(
        input={
            "tool_round": (tool_rounds + 1),
            "message_count": len(messages),
            "customer_email": state.get("customer_email"),
            "payment_id": state.get("payment_id"),
            "has_ui_context": (ui_context is not None),
            "retrieved_knowledge_domains": (retrieved_knowledge_domains),
            "intent": intent,
            "intent_action": (intent_action),
            "intent_confidence": (intent_confidence),
        }
    )

    response = await openrouter_client.chat.completions.create(
        model=settings.openrouter_chat_model,
        messages=llm_messages,
        tools=TOOLS,
        tool_choice="auto",
        temperature=0,
    )

    message = response.choices[0].message

    assistant_message = message.model_dump(
        exclude_none=True,
    )

    updated_messages = [
        *messages,
        assistant_message,
    ]

    update: dict = {
        "messages": (updated_messages),
        "tool_rounds": (tool_rounds + 1),
    }

    tool_call_names: list[str] = []

    if message.tool_calls:
        tool_call_names = [tool_call.function.name for tool_call in message.tool_calls]

    langfuse.update_current_span(
        output={
            "has_tool_calls": bool(message.tool_calls),
            "tool_calls": (tool_call_names),
        }
    )

    if not message.tool_calls:
        if not message.content:
            raise RuntimeError("LLM returned neither tool calls nor a text response")

        update["answer"] = message.content

    return update


@observe(
    name="langgraph-tools",
    as_type="chain",
    capture_input=False,
    capture_output=False,
)
async def tools_node(
    state: AgentState,
) -> dict:
    messages = list(state["messages"])

    last_message = messages[-1]

    tool_calls = last_message.get(
        "tool_calls",
        [],
    )

    intent = state.get("intent")

    retrieved_domains = set(
        state.get(
            "retrieved_knowledge_domains",
            [],
        )
    )

    langfuse.update_current_span(
        input={
            "tool_count": len(tool_calls),
            "tools": [tool_call["function"]["name"] for tool_call in tool_calls],
            "intent": intent,
            "intent_action": state.get("intent_action"),
            "retrieved_knowledge_domains": (sorted(retrieved_domains)),
        }
    )

    tool_messages: list[dict] = []

    approval_id: int | None = None
    approval_status: str | None = None

    executed_tool_count = 0
    skipped_knowledge_searches = 0

    async with AsyncSessionLocal() as db:
        for tool_call in tool_calls:
            tool_name = tool_call["function"]["name"]

            raw_arguments = tool_call["function"].get(
                "arguments",
                "{}",
            )

            try:
                arguments = json.loads(raw_arguments)
            except json.JSONDecodeError:
                arguments = {}

            with langfuse.start_as_current_observation(
                name=tool_name,
                as_type="tool",
                input=arguments,
            ) as tool_span:
                allowed = is_tool_allowed(
                    tool_name=tool_name,
                    intent=intent,
                )

                if not allowed:
                    tool_result = {
                        "success": False,
                        "blocked": True,
                        "error": (
                            "Tool execution blocked "
                            "by policy. "
                            "The current user intent "
                            "does not authorize "
                            "state-changing actions."
                        ),
                    }

                    tool_span.update(
                        output=tool_result,
                        metadata={
                            "policy_decision": ("blocked"),
                            "intent": intent,
                        },
                    )

                elif tool_name == "search_knowledge":
                    requested_domains = set(
                        arguments.get(
                            "domains",
                            [],
                        )
                    )

                    new_domains = requested_domains - retrieved_domains

                    if requested_domains and not new_domains:
                        skipped_knowledge_searches += 1

                        tool_result = {
                            "success": True,
                            "skipped": True,
                            "reason": (
                                "Knowledge for all "
                                "requested domains has "
                                "already been retrieved "
                                "successfully in this "
                                "workflow. Reuse the "
                                "existing search results."
                            ),
                            "requested_domains": (sorted(requested_domains)),
                            "already_retrieved_domains": (sorted(retrieved_domains)),
                        }

                        tool_span.update(
                            output=tool_result,
                            metadata={
                                "policy_decision": ("allowed"),
                                "retrieval_decision": ("skipped_duplicate"),
                                "intent": intent,
                            },
                        )

                    else:
                        search_arguments = dict(arguments)

                        if new_domains:
                            search_arguments["domains"] = sorted(new_domains)

                        try:
                            result = await execute_tool(
                                db=db,
                                tool_name=(tool_name),
                                arguments=(search_arguments),
                            )

                            executed_tool_count += 1

                            newly_retrieved = (
                                extract_retrieved_domains(result)
                                if isinstance(
                                    result,
                                    dict,
                                )
                                else set()
                            )

                            retrieved_domains.update(newly_retrieved)

                            tool_result = {
                                "success": True,
                                "data": result,
                            }

                            tool_span.update(
                                output=tool_result,
                                metadata={
                                    "policy_decision": ("allowed"),
                                    "retrieval_decision": ("executed"),
                                    "requested_domains": (sorted(requested_domains)),
                                    "searched_domains": (
                                        sorted(new_domains)
                                        if new_domains
                                        else arguments.get("domains")
                                    ),
                                    "newly_retrieved_domains": (
                                        sorted(newly_retrieved)
                                    ),
                                    "intent": intent,
                                },
                            )

                        except (
                            HTTPException,
                            ValueError,
                            KeyError,
                            TypeError,
                        ) as exc:
                            error_message = (
                                exc.detail
                                if isinstance(
                                    exc,
                                    HTTPException,
                                )
                                else str(exc)
                            )

                            tool_result = {
                                "success": False,
                                "error": (error_message),
                            }

                            tool_span.update(
                                output=tool_result,
                                level="ERROR",
                                status_message=(error_message),
                                metadata={
                                    "policy_decision": ("allowed"),
                                    "retrieval_decision": ("failed"),
                                    "intent": intent,
                                },
                            )

                else:
                    try:
                        result = await execute_tool(
                            db=db,
                            tool_name=tool_name,
                            arguments=arguments,
                        )

                        executed_tool_count += 1

                        tool_result = {
                            "success": True,
                            "data": result,
                        }

                        tool_span.update(
                            output=tool_result,
                            metadata={
                                "policy_decision": ("allowed"),
                                "intent": intent,
                            },
                        )

                        if tool_name == "create_refund_approval" and isinstance(
                            result,
                            dict,
                        ):
                            approval_id = result.get("id")

                            approval_status = result.get("status")

                    except (
                        HTTPException,
                        ValueError,
                        KeyError,
                        TypeError,
                    ) as exc:
                        error_message = (
                            exc.detail
                            if isinstance(
                                exc,
                                HTTPException,
                            )
                            else str(exc)
                        )

                        tool_result = {
                            "success": False,
                            "error": (error_message),
                        }

                        tool_span.update(
                            output=tool_result,
                            level="ERROR",
                            status_message=(error_message),
                            metadata={
                                "policy_decision": ("allowed"),
                                "intent": intent,
                            },
                        )

            tool_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": (tool_call["id"]),
                    "content": json.dumps(
                        tool_result,
                        default=str,
                    ),
                }
            )

    update: dict = {
        "messages": [
            *messages,
            *tool_messages,
        ],
        "retrieved_knowledge_domains": (sorted(retrieved_domains)),
    }

    if approval_id is not None:
        update["approval_id"] = approval_id

    if approval_status is not None:
        update["approval_status"] = approval_status

    langfuse.update_current_span(
        output={
            "requested_tools": len(tool_calls),
            "executed_tools": (executed_tool_count),
            "skipped_knowledge_searches": (skipped_knowledge_searches),
            "retrieved_knowledge_domains": (sorted(retrieved_domains)),
            "approval_id": approval_id,
            "approval_status": (approval_status),
            "intent": intent,
        }
    )

    return update
