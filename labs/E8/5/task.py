"""The conversation of an agent grows until it does not fit. AI cuts the oldest messages: the system prompt is lost, an
answer of a tool stays without its call, and the API refuses the request. Fix it.

size(message): the size of a message, the length of its JSON text; it is given.

shorten(messages, limit): returns a copy where every content of a "tool" message longer than limit characters is cut to
the first limit characters and "… [обрезано, было N знаков]" (N is the length before the cut). Other messages are the same.

compact(messages, limit, summarize, keep=4) → a new list; the old one is not changed.
- the sum of the sizes is not above limit: a copy without changes, summarize is not called;
- otherwise: all the "system" messages at the beginning and the first "user" message (the task) stay; the last `keep` messages stay;
  the messages between them are replaced by ONE message {"role": "user", "content": "Заметки о сделанном:\\n" + summarize(middle)};
- a "tool" message must never stand without the "assistant" message that asked for it: if the tail starts with "tool"
  messages, the tail is made longer to the left, down to and including this "assistant" message;
- there is nothing between the head and the tail: a copy without changes.
"""
import json
from collections.abc import Callable


def size(message: dict) -> int:
    return len(json.dumps(message, ensure_ascii=False))


def shorten(messages: list[dict], limit: int) -> list[dict]:
    for message in messages:
        message["content"] = message["content"][:limit]
    return messages


def compact(messages: list[dict], limit: int, summarize: Callable[[list[dict]], str], keep: int = 4) -> list[dict]:
    while sum(map(size, messages)) > limit:
        messages.pop(0)
    return messages
