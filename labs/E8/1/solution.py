import json
from collections.abc import Callable


def schema(name: str, description: str, properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": list(properties) if required is None else required,
        "additionalProperties": False}}}


def answer_calls(message: dict, functions: dict[str, Callable]) -> list[dict]:
    result = [message]
    for call in message.get("tool_calls") or []:
        value = functions[call["function"]["name"]](**json.loads(call["function"]["arguments"]))
        result.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(value, ensure_ascii=False)})
    return result
