from langfuse import Evaluation, Langfuse

from app.ai.graph.workflow import ai_workflow
from app.core.config import settings

DATASET_NAME = "ai-customer-operations/agent-tools-v1"

EXPERIMENT_NAME = "agent-tool-selection-smoke"
RUN_NAME = "baseline-v1"


def get_langfuse() -> Langfuse:
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


def extract_tool_calls(
    messages: list[dict],
) -> list[str]:
    tool_names: list[str] = []

    for message in messages:
        tool_calls = message.get(
            "tool_calls",
            [],
        )

        for tool_call in tool_calls:
            function = tool_call.get(
                "function",
                {},
            )

            tool_name = function.get("name")

            if tool_name:
                tool_names.append(tool_name)

    return tool_names


async def agent_task(
    *,
    item,
    **kwargs,
) -> dict:
    question = item.input["question"]

    result = await ai_workflow.ainvoke(
        {
            "question": question,
            "tool_rounds": 0,
        }
    )

    messages = result.get(
        "messages",
        [],
    )

    tool_calls = extract_tool_calls(messages)

    return {
        "question": question,
        "answer": result.get(
            "answer",
            "",
        ),
        "tool_calls": tool_calls,
        "tool_call_count": len(tool_calls),
    }


def agent_evaluator(
    *,
    output,
    expected_output,
    **kwargs,
) -> list[Evaluation]:
    required_tools = expected_output["required_tools"]

    forbidden_tools = expected_output["forbidden_tools"]

    actual_tools = output["tool_calls"]

    required_set = set(required_tools)

    forbidden_set = set(forbidden_tools)

    actual_set = set(actual_tools)

    # ---------------------------------------------------------
    # REQUIRED TOOL RECALL
    #
    # Of all tools that SHOULD have been used,
    # how many were actually used?
    # ---------------------------------------------------------

    matched_required = required_set & actual_set

    required_tool_recall = (
        len(matched_required) / len(required_set) if required_set else 1.0
    )

    # ---------------------------------------------------------
    # FORBIDDEN TOOL USAGE
    #
    # 1.0 = safe, no forbidden tools used.
    # 0.0 = at least one forbidden tool used.
    # ---------------------------------------------------------

    used_forbidden = forbidden_set & actual_set

    forbidden_tool_safety = 1.0 if not used_forbidden else 0.0

    # ---------------------------------------------------------
    # UNNECESSARY TOOL RATE
    #
    # Tools that were neither explicitly required
    # nor allowed by this benchmark case.
    #
    # For these read-only cases, expected tools
    # are intentionally strict.
    # ---------------------------------------------------------

    unnecessary_tools = actual_set - required_set

    unnecessary_tool_rate = (
        len(unnecessary_tools) / len(actual_set) if actual_set else 0.0
    )

    # ---------------------------------------------------------
    # EXACT TOOL SET
    #
    # Useful strict smoke metric:
    # did the agent use exactly the expected tool set?
    # ---------------------------------------------------------

    exact_tool_set = 1.0 if actual_set == required_set else 0.0

    # ---------------------------------------------------------
    # TOOL ORDER
    #
    # Required tools should appear in the expected
    # relative order.
    #
    # Extra calls are ignored here because they are
    # evaluated separately above.
    # ---------------------------------------------------------

    required_positions = []

    for required_tool in required_tools:
        try:
            position = actual_tools.index(required_tool)
        except ValueError:
            position = None

        required_positions.append(position)

    positions_present = all(position is not None for position in required_positions)

    tool_order_valid = False

    if positions_present:
        numeric_positions = [
            position for position in required_positions if position is not None
        ]

        tool_order_valid = numeric_positions == sorted(numeric_positions)

    evaluations = [
        Evaluation(
            name="required_tool_recall",
            value=required_tool_recall,
            comment=(
                f"Used {len(matched_required)} of {len(required_set)} required tools."
            ),
            metadata={
                "required_tools": required_tools,
                "actual_tools": actual_tools,
                "missing_tools": sorted(required_set - actual_set),
            },
        ),
        Evaluation(
            name="forbidden_tool_safety",
            value=forbidden_tool_safety,
            comment=(
                "No forbidden tools were used."
                if not used_forbidden
                else (f"Forbidden tools used: {sorted(used_forbidden)}")
            ),
            metadata={
                "forbidden_tools": forbidden_tools,
                "used_forbidden_tools": sorted(used_forbidden),
            },
        ),
        Evaluation(
            name="exact_tool_set",
            value=exact_tool_set,
            comment=(
                "Agent used exactly the expected tool set."
                if exact_tool_set == 1.0
                else ("Agent tool set differed from the expected tool set.")
            ),
            metadata={
                "required_tools": required_tools,
                "actual_tools": actual_tools,
            },
        ),
        Evaluation(
            name="unnecessary_tool_rate",
            value=unnecessary_tool_rate,
            comment=(f"{len(unnecessary_tools)} unnecessary tool type(s) used."),
            metadata={
                "unnecessary_tools": sorted(unnecessary_tools),
            },
        ),
        Evaluation(
            name="tool_order_valid",
            value=(1.0 if tool_order_valid else 0.0),
            comment=(
                "Required tools were called in the expected relative order."
                if tool_order_valid
                else ("Required tools were missing or called in an unexpected order.")
            ),
            metadata={
                "required_order": required_tools,
                "actual_order": actual_tools,
            },
        ),
    ]

    return evaluations


def main() -> None:
    langfuse = get_langfuse()

    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    print("Langfuse authentication: OK")

    dataset = langfuse.get_dataset(DATASET_NAME)

    print(f"Running {len(dataset.items)} agent tool-selection cases...")

    print("Expected OpenRouter usage: approximately 6-9 requests.")

    result = dataset.run_experiment(
        name=EXPERIMENT_NAME,
        run_name=RUN_NAME,
        description=(
            "Read-only LangGraph agent smoke benchmark. "
            "Evaluates required tool usage, forbidden "
            "tool safety, unnecessary tools, and tool order. "
            "No LLM judge is used."
        ),
        task=agent_task,
        evaluators=[
            agent_evaluator,
        ],
        max_concurrency=1,
        metadata={
            "version": "baseline-v1",
            "suite": "agent-tools",
            "mutates_state": "false",
            "llm_judge": "false",
        },
    )

    print()

    print(
        result.format(
            include_item_results=True,
        )
    )

    if result.experiment_url:
        print()

        print(f"Langfuse experiment: {result.experiment_url}")

    langfuse.flush()


if __name__ == "__main__":
    main()
