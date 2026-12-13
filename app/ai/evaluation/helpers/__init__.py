import json
from typing import Any


def extract_tool_calls(
    messages: list[dict[str, Any]],
) -> list[str]:
    tool_names: list[str] = []

    for message in messages:
        for tool_call in message.get(
            "tool_calls",
            [],
        ):
            tool_name = tool_call.get("function", {}).get("name")

            if tool_name:
                tool_names.append(tool_name)

    return tool_names


def extract_tool_results(
    messages: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    call_names: dict[str, str] = {}

    results: dict[
        str,
        list[dict[str, Any]],
    ] = {}

    for message in messages:
        for tool_call in message.get(
            "tool_calls",
            [],
        ):
            tool_call_id = tool_call.get("id")

            tool_name = tool_call.get("function", {}).get("name")

            if tool_call_id and tool_name:
                call_names[tool_call_id] = tool_name

        if message.get("role") != "tool":
            continue

        tool_call_id = message.get("tool_call_id")

        tool_name = call_names.get(tool_call_id)

        if not tool_name:
            continue

        raw_content = message.get(
            "content",
            "{}",
        )

        try:
            content = json.loads(raw_content)
        except json.JSONDecodeError:
            continue

        results.setdefault(
            tool_name,
            [],
        ).append(content)

    return results


def first_successful_tool_data(
    tool_results: dict[
        str,
        list[dict[str, Any]],
    ],
    tool_name: str,
) -> dict[str, Any] | None:
    for result in tool_results.get(
        tool_name,
        [],
    ):
        data = result.get("data")

        if result.get("success") and isinstance(data, dict):
            return data

    return None


def order_is_valid(
    actual_tools: list[str],
    required_order: list[str],
) -> bool:
    positions: list[int] = []

    start_index = 0

    for required_tool in required_order:
        try:
            position = actual_tools.index(
                required_tool,
                start_index,
            )
        except ValueError:
            return False

        positions.append(position)

        start_index = position + 1

    return positions == sorted(positions)
