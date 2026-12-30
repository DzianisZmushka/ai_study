"""AI wrote a request with a JSON Schema. The answer is always valid JSON, and still the accounting got a VAT
that is not in the document. Fix the schema and the reading of the answer.

schema() returns a JSON Schema of an invoice, an object with exactly these fields:
- supplier: string; number: string or null; date: string; total: number; vat: number or null;
- all five are required, other fields are forbidden.

read(content, finish_reason) returns a dict. It raises ValueError with a clear text if:
- finish_reason is "length": the answer was cut;
- the text is not JSON or not an object. It never repairs the text by itself.
"""
import json


def schema() -> dict:
    fields = {
        "supplier": {"type": "string"},
        "number": {"type": "string"},
        "date": {"type": "string"},
        "total": {"type": "string"},
        "vat": {"type": "number"},
    }
    return {"type": "object", "properties": fields, "required": ["supplier", "total"]}


def read(content: str, finish_reason: str) -> dict:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return json.loads(content[: content.rfind(",")] + "}")
