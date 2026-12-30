"""What happens between "the model asked for a tool" and "the tool answered". AI wrote both halves with mistakes.

schema(name, description, properties, required=None) → a description of a tool for the API:
{"type": "function", "function": {"name", "description", "parameters": {"type": "object", "properties": properties,
 "required": required or all the names of properties, "additionalProperties": False}}}

answer_calls(message, functions) → the list of messages that go to the model after this message. message is a dictionary
{"role": "assistant", "content", "tool_calls": [{"id", "type", "function": {"name", "arguments"}}]}, arguments is JSON TEXT.
The first item is the message itself, then for every call {"role": "tool", "tool_call_id": id of the call,
"content": the result as JSON text with Russian letters as they are}. A message without calls: only the message itself.
"""
import json
from collections.abc import Callable


def schema(name: str, description: str, properties: dict, required: list[str] | None = None) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": properties}}


def answer_calls(message: dict, functions: dict[str, Callable]) -> list[dict]:
    call = message["tool_calls"][0]["function"]
    result = functions[call["name"]](call["arguments"])
    return [{"role": "user", "content": json.dumps(result)}]
