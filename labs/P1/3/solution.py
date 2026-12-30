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
    if path.suffix.lower() == ".pdf":
        text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    elif path.suffix.lower() == ".txt":
        text = path.read_text(encoding="utf-8")
    else:
        raise ValueError(f"unknown type of file: {path.name}")
    if sum(map(str.isalnum, text)) < 20:
        raise NeedsOcr(path.name)
    return text


def check(text: str, fields: dict) -> list[str]:
    problems = [f"{name}: пусто" for name in ("supplier", "date", "total", "net") if fields.get(name) in (None, "")]
    net, vat, total = (fields.get(name) for name in ("net", "vat", "total"))
    if net is not None and total is not None and abs(net + (vat or 0) - total) > 0.01:
        problems.append("суммы не сходятся")
    plain = " ".join(text.lower().split())
    for name in ("supplier", "number", "net", "vat", "total"):
        value = fields.get(name)
        if value is None:
            continue
        found = " ".join(value.lower().split()) in plain if isinstance(value, str) else found_sum(text, value)
        if not found:
            problems.append(f"{name}: нет в документе")
    return problems


def process(path: Path, ask: Callable[[list[dict]], str]) -> dict:
    fields = None
    try:
        text = read(path)
        fields = json.loads(ask([{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]))
        problems = check(text, fields)
    except NeedsOcr:
        problems = ["скан: нужен OCR"]
    except json.JSONDecodeError:
        problems = ["ответ модели не разобран"]
    except Exception as error:  # one bad file must not stop the night
        fields, problems = None, [f"сбой: {type(error).__name__}"]
    return {"file": path.name, "fields": fields, "problems": problems, "status": "review" if problems else "auto"}
