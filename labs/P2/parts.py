"""Shared parts of the project: files, models and your own tasks from E6, E7 and P2. Used by the scripts of the lessons."""
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LABS = HERE.parent
DATA = HERE / "data"
sys.path.insert(0, str(LABS))
from common.llm import ask, embed as _embed  # noqa: E402, F401

QUERY = "Instruct: Given a question, find the passage that answers it\nQuery:"
USERS = json.loads((HERE / "users.json").read_text(encoding="utf-8")) if (HERE / "users.json").exists() else {}


def load(module: str, number: int):
    """Your task.py of the lesson, for example load("E7", 3)."""
    name = f"{module}_{number}"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, LABS / module / str(number) / "task.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


def read_csv(path: Path) -> str:
    """Every row becomes a sentence that is clear without the header (E7.2)."""
    with path.open(encoding="utf-8", newline="") as file:
        return "\n".join(load("E7", 2).rows_to_text(list(csv.reader(file))))


def read_pdf(path: Path) -> str:
    """Text without headers and footers, tables as sentences. A scan gives an empty string."""
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            tables = page.find_tables()
            rest = page
            for table in tables:
                rest = rest.outside_bbox(table.bbox)
            lines = (rest.extract_text() or "").splitlines()
            rows = [row for table in tables for row in load("E7", 2).rows_to_text(table.extract())]
            pages.append("\n".join([*lines[:-1], *rows, *lines[-1:]]))  # the footer stays the last line for clean()
    return load("E7", 2).clean(pages)


READERS = {".md": lambda path: path.read_text(encoding="utf-8"), ".csv": read_csv, ".pdf": read_pdf}


def corpus() -> list[dict]:
    """Documents of the company after your P2.2: [{"name", "title", "access", "date", "replaced_by", "text"}]"""
    return load("P2", 2).load_corpus(HERE / "docs", READERS)["docs"]


def facts(half: str = "") -> list[dict]:
    rows = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    return [row for row in rows if half in ("", row["half"])]


def embed(texts: list[str]) -> np.ndarray:
    """Vectors of texts, 16 in one request."""
    return np.array([v for i in range(0, len(texts), 16) for v in _embed(texts[i:i + 16])], dtype=np.float32)


def plain(text: str) -> str:
    """One space between words, no spaces inside numbers: "12 500" and "12500" are the same."""
    text = " ".join(text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2011", "-").split()).lower().replace("ё", "е")
    return re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", text)


def has(text: str, part: str) -> bool:
    """Is the part in the text? A number must stand alone: 90 is not found in 900, and 2 is not found in 1–2. A word is compared from
    its beginning: "три" is not found in "внутри". "^нет": the text must begin with this word."""
    text, part = plain(text), plain(part)
    if re.fullmatch(r"\d+(?:[.,]\d+)?", part):
        return re.search(rf"(?<![\d.,])(?<!\b\d[-–—]){re.escape(part)}(?![.,]?\d)", text) is not None
    if part.startswith("^"):
        return re.match(rf"\W*{re.escape(part[1:])}\b", text) is not None
    return re.search(rf"(?<!\w){re.escape(part)}", text) is not None


def unmarked(answer: str) -> str:
    """The answer without the numbers of sources: [2] is not a "2"."""
    return re.sub(r"\[[^\]]*\d[^\]]*\]", " ", answer)


REFUSAL = re.compile(r"этого нет|нет (?:\w+ )?(?:информации|данных|сведений|ответа|упоминани\w*)|(?:информаци[яи]|данны[ех]|сведени[йя]|ответа?) (?:нет|отсутству\w*)"
                     r"|отсутству\w* (?:информация|данные|сведения)|не (?:указан|содерж|упомина|упомянут|говорится|сказано|найден)\w*")


def refused(answer: str) -> bool:
    return REFUSAL.search(plain(answer)) is not None


def is_right(fact: dict, answer: str) -> bool:
    """Every group of "must" is present (any of its variants). No "must": the right answer is a refusal. The words of a refusal
    are removed first: "в документах этого нет" is not the answer "нет" to "can we do it?"."""
    if not fact["must"]:
        return refused(answer) and not leaked(fact, answer)
    answer = REFUSAL.sub(" ", plain(unmarked(answer)))
    return all(any(has(answer, part) for part in group) for group in fact["must"])


def leaked(fact: dict, text: str) -> bool:
    """A closed answer is in the text. Only the facts of the kind "права" have "secret"."""
    return any(has(text, part) for part in fact.get("secret", []))
