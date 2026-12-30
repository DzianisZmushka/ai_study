"""Extract 12 invoices with checks and retries. task.py must be ready. 2-7 minutes.

Usage: uv run python E4/2/retry.py [weak [clear]]
"weak": the prompt does not say how to write the date. See what a retry can fix and what it cannot.
"clear": a wrong date is explained to the model in simple words, not with the English text of Pydantic.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LABS))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", Path(__file__).with_name("task.py"))
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

SCHEMA = {
    "type": "object",
    "properties": {
        "supplier": {"type": "string"},
        "number": {"anyOf": [{"type": "string"}, {"type": "null"}]},
        "date": {"type": "string"},
        "net": {"type": "number"},
        "vat": {"anyOf": [{"type": "number"}, {"type": "null"}]},
        "total": {"type": "number"},
    },
    "required": ["supplier", "number", "date", "net", "vat", "total"],
    "additionalProperties": False,
}
FORMAT = {"type": "json_schema", "json_schema": {"name": "invoice", "strict": True, "schema": SCHEMA}}
if "weak" in sys.argv:
    task.PROMPT = task.PROMPT.replace(" в виде ГГГГ-ММ-ДД", "")


CLEAR = "date: нужна дата счёта в виде ГГГГ-ММ-ДД, например 2025-03-04. Верни весь JSON, остальные поля не меняй."


def model(messages: list[dict]) -> str:
    if "clear" in sys.argv and "valid date" in messages[-1]["content"]:
        messages = [*messages[:-1], {"role": "user", "content": CLEAR}]
    answers.append(ask(messages, "strong" if "strong" in sys.argv else "",
                       temperature=0, max_tokens=200, response_format=FORMAT))
    return answers[-1]


started, table = time.perf_counter(), {}
for case in json.loads((LABS / "E4" / "invoices.json").read_text(encoding="utf-8")):
    answers = []
    invoice, errors = task.extract(case["text"], model)
    if invoice is None:
        verdict = "человеку"
    else:
        data, truth = invoice.model_dump(mode="json"), case["truth"]
        wrong = {k: data[k] for k in truth if data[k] != truth[k]}
        verdict = ("НЕЗАМЕЧЕННАЯ ОШИБКА " + str(wrong)) if wrong else "верно"
    table[verdict.split(" {")[0]] = table.get(verdict.split(" {")[0], 0) + 1
    print(f"{case['truth']['number'] or 'б/н':<12} попыток {len(answers)}  {verdict}")
    for error in errors:
        print("      ", error[:150])
    if len(answers) > 1 and invoice:
        print("       до исправления:", answers[0].replace("\n", " ")[:200])
print(table, f"{(time.perf_counter() - started) / 12:.1f} с на счёт")
