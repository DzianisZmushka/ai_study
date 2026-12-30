"""Three ways to ask for JSON, 12 invoices. About 1 minute per way.

Usage: uv run python E4/1/modes.py prompt|json_object|json_schema|no_null
"""
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402

PROMPT = """Извлеки данные из счёта. Верни JSON с полями:
supplier — кто выставил счёт, с формой собственности
number — номер счёта, null если номера нет
date — дата счёта в виде ГГГГ-ММ-ДД
total — вся сумма счёта с НДС, число
vat — сумма НДС, число, null если НДС нет"""
FIELDS = ["supplier", "number", "date", "total", "vat"]


def schema(nullable: bool = True) -> dict:
    def field(kind: str, may_be_null: bool = False) -> dict:
        return {"anyOf": [{"type": kind}, {"type": "null"}]} if may_be_null and nullable else {"type": kind}
    fields = {"supplier": field("string"), "number": field("string", True), "date": field("string"),
              "total": field("number"), "vat": field("number", True)}
    return {"type": "object", "properties": fields, "required": FIELDS, "additionalProperties": False}


def as_format(body: dict) -> dict:
    return {"type": "json_schema", "json_schema": {"name": "invoice", "strict": True, "schema": body}}


MODES = {"prompt": {}, "json_object": {"response_format": {"type": "json_object"}},
         "json_schema": {"response_format": as_format(schema())},
         "no_null": {"response_format": as_format(schema(nullable=False))}}
mode = sys.argv[1] if len(sys.argv) > 1 else "json_schema"
invoices = json.loads((LABS / "E4" / "invoices.json").read_text(encoding="utf-8"))
ask("Привет", max_tokens=1)  # load the model
parsed, right, started = 0, dict.fromkeys(FIELDS, 0), time.perf_counter()
for invoice in invoices:
    answer = ask([{"role": "system", "content": PROMPT}, {"role": "user", "content": invoice["text"]}],
                 temperature=0, max_tokens=200, **MODES[mode])
    try:
        data = json.loads(answer)
        parsed += 1
    except json.JSONDecodeError:
        if parsed == 0:
            print("json.loads не справился, ответ начинается так:", repr(answer[:30]))
        data = json.loads(answer[answer.find("{"): answer.rfind("}") + 1])  # only to compare the content
    truth = invoice["truth"]
    for field in FIELDS:
        right[field] += data.get(field, "?") == truth[field]
    if wrong := {f: data.get(f, "?") for f in FIELDS if data.get(f, "?") != truth[f]}:
        print("  ", truth["number"], wrong)
print(f"{mode}: разобрано {parsed} из {len(invoices)}, верно по полям {right}, "
      f"{(time.perf_counter() - started) / len(invoices):.1f} с на счёт")
