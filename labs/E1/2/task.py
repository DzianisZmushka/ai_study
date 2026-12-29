"""AI wrote this function: it cuts a long chat to fit into the context window.

After release users complained: in long chats the assistant stops following its rules.
Find out why and fix it. If even the last message does not fit, raise ValueError.
count(text) returns the number of tokens in a text.
"""
from collections.abc import Callable


def fit_history(messages: list[dict], limit: int, count: Callable[[str], int]) -> list[dict]:
    kept, used = [], 0
    for message in reversed(messages):
        size = count(message["content"])
        if used + size > limit:
            break
        kept.append(message)
        used += size
    return kept[::-1]
