"""Documents and questions of this module, and the calls of the models. Used by the scripts of the lessons."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common.llm import ask as _ask  # noqa: E402
from common.llm import embed as _embed  # noqa: E402

QUERY = "Instruct: Given a question, find the passage that answers it\nQuery:"
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))


def load(number: int):
    """Your task.py of the lesson E7.<number>."""
    spec = importlib.util.spec_from_file_location(f"task{number}", HERE / str(number) / "task.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def documents() -> list[dict]:
    """[{"name", "title", "date", "access", "replaced_by" or None, "text"}]"""
    result = []
    for path in sorted((HERE / "docs").glob("*.md")):
        _, head, text = path.read_text(encoding="utf-8").split("---\n", 2)
        meta = dict(line.split(": ", 1) for line in head.splitlines())
        result.append({"name": path.name, "replaced_by": None, **meta, "text": text.strip()})
    return result


def public() -> list[dict]:
    """What a client may read: nothing internal, nothing old."""
    return [d for d in documents() if d["access"] == "all" and not d["replaced_by"]]


def embed(texts: list[str]) -> np.ndarray:
    """Vectors of documents, 16 texts in one request."""
    return np.array([v for i in range(0, len(texts), 16) for v in _embed(texts[i:i + 16])], dtype=np.float32)


def embed_query(text: str) -> np.ndarray:
    return embed([QUERY + text])[0]


def ask(prompt, role: str = "main", **params) -> str:
    return _ask(prompt, role, **{"temperature": 0, "max_tokens": 200, **params})


def is_right(row: dict, answer: str) -> bool:
    """A quick check by numbers and roots of words. For questions without an answer: did the model refuse?"""
    text = answer.lower().replace("\u00a0", " ")
    refused = "этого нет" in text or "нет информации" in text
    if not row["must"]:
        return refused
    return not refused and any(part.lower() in text for part in row["must"])
