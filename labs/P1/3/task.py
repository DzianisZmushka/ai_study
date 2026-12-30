"""The baseline of the project. AI wrote a pipeline that never complains: a scan becomes an empty invoice,
a wrong sum goes to the accounting. Fix it.

read(path): text of a .txt (utf-8) or .pdf file (pypdf, pages joined with a new line). A file with fewer than 20 letters
and digits has no text layer, it is a scan: NeedsOcr. Another extension: ValueError.

check(text, fields): list of problems, in this order:
- "<field>: пусто" for supplier, date, total and net equal to None or "";
- "суммы не сходятся" if net, total are there and net + (vat or 0) differs from total by more than 0.01;
- "<field>: нет в документе" for supplier, number, net, vat, total that are not None and are not in the text.
  Strings are compared without case and extra spaces, sums by found_sum(text, value).

process(path, ask): ask(messages) returns JSON text. Returns {"file": name, "fields": dict or None, "problems": list,
"status": "auto" | "review"}. Without problems the status is auto. NeedsOcr → problems ["скан: нужен OCR"],
an answer that is not JSON → ["ответ модели не разобран"], any other failure
(a broken file, a timeout of the model) → ["сбой: <type of the exception>"], fields None in all these cases.
It never raises because of one file.
"""
import json
import re
from collections.abc import Callable
from pathlib import Path

from pypdf import PdfReader

PROMPT = """Извлеки данные из счёта или накладной. Верни JSON с полями:
supplier — кто выставил документ, вместе с формой собственности
number — номер документа, null если номера нет
date — дата документа в виде ГГГГ-ММ-ДД
net — сумма без НДС, число
vat — сумма НДС, число, null если НДС нет
total — вся сумма документа, число"""


class NeedsOcr(Exception):
    """The file is a picture."""


def found_sum(text: str, value: float) -> bool:
    """Is the sum in the text? 12 500,50 = 12500.5 = 12.500,50; "500" inside "9 500" does not count."""
    whole, cents = f"{value:.2f}".split(".")
    digits = r"[\s.,]?".join(re.findall(r"\d{1,3}(?=(?:\d{3})*$)", whole))
    tail = rf"[.,]{cents}" if cents != "00" else r"(?:[.,]00?)?"
    return re.search(rf"(?<!\d)(?<!\d[\s.,]){digits}{tail}(?![.,]?\d)", text) is not None


def read(path: Path) -> str:
    if path.suffix == ".pdf":
        return "".join(page.extract_text() for page in PdfReader(path).pages)
    return path.read_text(encoding="utf-8")


def check(text: str, fields: dict) -> list[str]:
    return []


def process(path: Path, ask: Callable[[list[dict]], str]) -> dict:
    text = read(path)
    fields = json.loads(ask([{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]))
    return {"file": path.name, "fields": fields, "problems": check(text, fields), "status": "auto"}
