KNOWN = {"temperature", "top_p", "max_tokens", "stop", "seed", "n", "reasoning_effort"}
ROLES = {"system", "user", "assistant"}


def build_request(model: str, messages: list[dict], **params) -> dict:
    if unknown := params.keys() - KNOWN:
        raise ValueError(f"unknown parameters: {', '.join(sorted(unknown))}")
    if wrong := {m["role"] for m in messages} - ROLES:
        raise ValueError(f"unknown roles: {', '.join(sorted(wrong))}")
    if params.get("n") not in (None, 1):
        raise ValueError("n: send several requests instead, some servers ignore this parameter")
    # "is not None", because temperature=0 is a real value
    return {"model": model, "messages": messages, **{k: v for k, v in params.items() if v is not None}}
