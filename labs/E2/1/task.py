"""AI wrote a request builder. It looks careful, but bad requests still reach the server,
and the server says nothing. Find the mistakes and fix them.

build_request must:
- raise ValueError for a parameter that is not in KNOWN (the message must name it);
- raise ValueError for a role that is not in ROLES;
- raise ValueError for n other than 1: Ollama silently returns one answer;
- drop only the parameters that are None.
"""
KNOWN = {"temperature", "top_p", "max_tokens", "stop", "seed", "n", "reasoning_effort"}
ROLES = {"system", "user", "assistant"}


def build_request(model: str, messages: list[dict], **params) -> dict:
    params = {name: value for name, value in params.items() if value and name in KNOWN}
    return {"model": model, "messages": messages, **params}
