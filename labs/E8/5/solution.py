import json
from collections.abc import Callable


def size(message: dict) -> int:
    return len(json.dumps(message, ensure_ascii=False))


def shorten(messages: list[dict], limit: int) -> list[dict]:
    def cut(message: dict) -> dict:
        text = message.get("content") or ""
        if message["role"] != "tool" or len(text) <= limit:
            return dict(message)
        return {**message, "content": f"{text[:limit]}… [обрезано, было {len(text)} знаков]"}

    return [cut(message) for message in messages]


def compact(messages: list[dict], limit: int, summarize: Callable[[list[dict]], str], keep: int = 4) -> list[dict]:
    if sum(map(size, messages)) <= limit:
        return list(messages)
    start = 0
    while start < len(messages) and messages[start]["role"] == "system":
        start += 1
    if start < len(messages) and messages[start]["role"] == "user":
        start += 1
    end = max(len(messages) - keep, start)
    while end > start and messages[end]["role"] == "tool":
        end -= 1
    if end <= start:
        return list(messages)
    notes = {"role": "user", "content": f"Заметки о сделанном:\n{summarize(messages[start:end])}"}
    return [*messages[:start], notes, *messages[end:]]
