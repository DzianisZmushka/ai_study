"""The same 12 invoices from three sources: clean text, text after OCR, and the picture itself.

Usage: uv run python E4/4/sources.py text|ocr|image
text and ocr: about a minute. image: several minutes, the model looks at the scans itself.
ocr.json was made with Tesseract 5 from the files in scans/.
"""
import base64
import importlib.util
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from common.llm import ask  # noqa: E402

spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

PROMPT = """Извлеки данные из счёта. Верни JSON с полями:
supplier — кто выставил счёт, с формой собственности
number — номер счёта, null если номера нет
date — дата счёта в виде ГГГГ-ММ-ДД
total — вся сумма счёта с НДС, число
vat — сумма НДС, число, null если НДС нет"""


def maybe(kind: str) -> dict:
    return {"anyOf": [{"type": kind}, {"type": "null"}]}


FIELDS = {"supplier": {"type": "string"}, "number": maybe("string"), "date": {"type": "string"},
          "total": {"type": "number"}, "vat": maybe("number")}
SCHEMA = {"type": "object", "properties": FIELDS, "required": list(FIELDS), "additionalProperties": False}

source = sys.argv[1] if len(sys.argv) > 1 else "text"
invoices = json.loads((HERE.parent / "invoices.json").read_text(encoding="utf-8"))
ocr = json.loads((HERE / "ocr.json").read_text(encoding="utf-8"))


def content(index: int):
    if source == "image":
        data = base64.b64encode((HERE / "scans" / f"{index + 1:02}.jpg").read_bytes()).decode()
        return [{"type": "text", "text": "Счёт на картинке."},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}]
    return ocr[index] if source == "ocr" else invoices[index]["text"]


ask("Привет", max_tokens=1)  # load the model
answers, started = [], time.perf_counter()
for index, invoice in enumerate(invoices):
    answer = json.loads(ask(
        [{"role": "system", "content": PROMPT}, {"role": "user", "content": content(index)}],
        temperature=0, max_tokens=200,
        response_format={"type": "json_schema", "json_schema": {"name": "invoice", "strict": True, "schema": SCHEMA}}))
    answers.append(answer)
    text = ocr[index] if source == "ocr" else invoice["text"]
    for field, value in invoice["truth"].items():
        if answer[field] != value:
            seen = "есть в тексте" if task.grounded(answer[field], text) else "НЕТ в тексте"
            print(f"   {invoice['truth']['number'] or 'б/н':<11} {field:<9} {answer[field]!r} вместо {value!r}: {seen}")
seconds = (time.perf_counter() - started) / len(invoices)
report = task.by_field(answers, [i["truth"] for i in invoices])
print(source, {field: f"{share:.0%}" for field, share in report.items()}, f"{seconds:.1f} с на счёт")
