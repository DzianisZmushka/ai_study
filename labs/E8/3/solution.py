import json
from collections import Counter
from collections.abc import Callable


def _execute(tools: dict[str, Callable], name: str, arguments: str):
    if name not in tools:
        return {"error": f"no tool {name}, there are: {', '.join(tools)}"}
    try:
        values = json.loads(arguments or "{}")
        if not isinstance(values, dict):
            return {"error": "arguments must be a JSON object"}
        return tools[name](**values)
    except Exception as error:  # the model reads the text and tries again
        return {"error": f"{type(error).__name__}: {error}"}


def _key(name: str, arguments: str) -> str:
    try:
        arguments = json.dumps(json.loads(arguments or "{}"), sort_keys=True)
    except ValueError:
        pass
    return f"{name} {arguments}"


def run_agent(messages: list[dict], tools: dict[str, Callable], call: Callable[[list[dict]], dict], max_steps: int = 8) -> dict:
    messages, seen = list(messages), Counter()

    def result(answer: str, steps: int, stopped: str) -> dict:
        return {"answer": answer, "messages": messages, "steps": steps, "stopped": stopped}

    for step in range(1, max_steps + 1):
        message = call(messages)
        messages.append(message)
        if not message.get("tool_calls"):
            return result(message["content"] or "", step, "done")
        for tool_call in message["tool_calls"]:
            name, arguments = tool_call["function"]["name"], tool_call["function"]["arguments"]
            seen[_key(name, arguments)] += 1
            if seen[_key(name, arguments)] == 3:
                return result("", step, "loop")
            content = json.dumps(_execute(tools, name, arguments), ensure_ascii=False, default=str)
            messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": content})
    return result("", max_steps, "steps")
