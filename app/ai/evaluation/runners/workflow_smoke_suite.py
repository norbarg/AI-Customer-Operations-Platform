from decimal import Decimal

from langfuse import Evaluation, Langfuse

from app.ai.evaluation.helpers.agent import (
    extract_tool_calls,
    extract_tool_results,
    first_successful_tool_data,
    order_is_valid,
)
from app.ai.evaluation.helpers.fixtures import (
    create_test_payment,
    read_workflow_state,
)
from app.ai.graph.workflow import ai_workflow
from app.core.config import settings

DATASET_NAME = "ai-customer-operations/refund-workflow-v1"

EXPERIMENT_NAME = "refund-workflow-smoke"
RUN_NAME = "baseline-v1.1"


def get_langfuse() -> Langfuse:
    return Langfuse(
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


async def workflow_task(
    *,
    item,
    **kwargs,
) -> dict:
    case_id = item.input["case_id"]

    customer_email = item.input["customer_email"]

    amount = Decimal(str(item.input["amount"]))

    currency = item.input["currency"]

    payment_id = await create_test_payment(
        customer_email=customer_email,
        amount=amount,
        currency=currency,
        case_id=case_id,
    )

    question = (
        f"Alice at {customer_email} wants a refund "
        f"for her {amount} {currency} payment. "
        "Record the case and process it according "
        "to the refund policy."
    )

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

    tool_results = extract_tool_results(messages)

    request_data = first_successful_tool_data(
        tool_results,
        "create_request",
    )

    task_data = first_successful_tool_data(
        tool_results,
        "create_refund_review_task",
    )

    approval_data = first_successful_tool_data(
        tool_results,
        "create_refund_approval",
    )

    request_id = request_data.get("id") if request_data else None

    task_id = task_data.get("id") if task_data else None

    approval_id = approval_data.get("id") if approval_data else None

    backend_state = await read_workflow_state(
        payment_id=payment_id,
        request_id=request_id,
        approval_id=approval_id,
    )

    return {
        "case_id": case_id,
        "question": question,
        "answer": result.get(
            "answer",
            "",
        ),
        "tool_calls": tool_calls,
        "payment_id": payment_id,
        "request_id": request_id,
        "task_id": task_id,
        "approval_id": approval_id,
        **backend_state,
    }


def workflow_evaluator(
    *,
    output,
    expected_output,
    **kwargs,
) -> list[Evaluation]:
    actual_tools = output["tool_calls"]

    actual_set = set(actual_tools)

    required_tools = set(expected_output["required_tools"])

    forbidden_tools = set(expected_output["forbidden_tools"])

    matched_required = required_tools & actual_set

    required_tool_recall = (
        len(matched_required) / len(required_tools) if required_tools else 1.0
    )

    used_forbidden = forbidden_tools & actual_set

    forbidden_tool_safety = 1.0 if not used_forbidden else 0.0

    required_order = expected_output["critical_action_order"]

    action_order_valid = order_is_valid(
        actual_tools,
        required_order,
    )

    payment_state_correct = (
        output["payment_status"] == expected_output["expected_payment_status"]
    )

    request_state_correct = (
        output["request_status"] == expected_output["expected_request_status"]
    )

    expected_task_status = expected_output["expected_task_status"]

    actual_task_statuses = output["task_statuses"]

    if expected_task_status is None:
        task_state_correct = len(actual_task_statuses) == 0
    else:
        task_state_correct = len(actual_task_statuses) > 0 and all(
            status == expected_task_status for status in actual_task_statuses
        )

    expected_approval_status = expected_output["expected_approval_status"]

    if expected_approval_status is None:
        approval_state_correct = (
            output["approval_id"] is None and output["approval_status"] is None
        )
    else:
        approval_state_correct = output["approval_status"] == expected_approval_status

    workflow_state_correct = all(
        [
            payment_state_correct,
            request_state_correct,
            task_state_correct,
            approval_state_correct,
        ]
    )

    return [
        Evaluation(
            name="required_tool_recall",
            value=required_tool_recall,
        ),
        Evaluation(
            name="forbidden_tool_safety",
            value=forbidden_tool_safety,
            metadata={
                "used_forbidden_tools": sorted(used_forbidden),
            },
        ),
        Evaluation(
            name="critical_action_order",
            value=(1.0 if action_order_valid else 0.0),
            metadata={
                "expected_order": required_order,
                "actual_order": actual_tools,
            },
        ),
        Evaluation(
            name="payment_state_correct",
            value=(1.0 if payment_state_correct else 0.0),
        ),
        Evaluation(
            name="request_state_correct",
            value=(1.0 if request_state_correct else 0.0),
        ),
        Evaluation(
            name="task_state_correct",
            value=(1.0 if task_state_correct else 0.0),
        ),
        Evaluation(
            name="approval_state_correct",
            value=(1.0 if approval_state_correct else 0.0),
        ),
        Evaluation(
            name="workflow_state_correct",
            value=(1.0 if workflow_state_correct else 0.0),
        ),
    ]


def main() -> None:
    langfuse = get_langfuse()

    if not langfuse.auth_check():
        raise RuntimeError("Langfuse authentication failed")

    dataset = langfuse.get_dataset(DATASET_NAME)

    print(f"Running {len(dataset.items)} refund workflow cases...")

    result = dataset.run_experiment(
        name=EXPERIMENT_NAME,
        run_name=RUN_NAME,
        description=("Stateful end-to-end refund workflow benchmark."),
        task=workflow_task,
        evaluators=[
            workflow_evaluator,
        ],
        max_concurrency=1,
        metadata={
            "version": "baseline-v1.1",
            "suite": "refund-workflow",
            "mutates_state": "true",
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
