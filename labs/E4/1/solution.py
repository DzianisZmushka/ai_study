import json


def _nullable(kind: str) -> dict:
    return {"anyOf": [{"type": kind}, {"type": "null"}]}


def schema() -> dict:
    fields = {
        "supplier": {"type": "string"},
        "number": _nullable("string"),
        "date": {"type": "string"},
        "total": {"type": "number"},
        "vat": _nullable("number"),
    }
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def read(content: str, finish_reason: str) -> dict:
    if finish_reason == "length":
        raise ValueError("the answer was cut: raise max_tokens")
    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError(f"not JSON: {content[:80]!r}") from error
    if not isinstance(data, dict):
        raise ValueError(f"expected an object, got {type(data).__name__}")
    return data
