"""The parts you wrote in this module, put together. Used by the scripts of the lessons."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common.llm import embed  # noqa: E402

DOCS = json.loads((HERE / "docs.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
TEXTS = {d["id"]: f"{d['title']}. {d['text']}" for d in DOCS}
IDS = list(TEXTS)
KINDS = ("смысл", "код", "точно")
PREFIX = "Instruct: Given a question of a customer, find the article that answers it\nQuery:"


def load(number: int):
    """Your task.py of the lesson E6.<number>."""
    spec = importlib.util.spec_from_file_location(f"task{number}", HERE / str(number) / "task.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def by_meaning():
    """search(query, n) → ids of the articles, the nearest vectors first."""
    embedder = load(3).Embedder(lambda part: embed(part), PREFIX)
    matrix = embedder.docs(list(TEXTS.values()))
    return lambda query, n: [IDS[i] for i in np.argsort(-(matrix @ embedder.query(query)))[:n]]


def by_words():
    """search(query, n) → ids of the articles, the best BM25 score first."""
    index = load(5).BM25(list(TEXTS.values()))
    return lambda query, n: [IDS[i] for i, _ in index.search(query, n)]


def show(name: str, found: list[list[int]], ms: float | None = None) -> None:
    """One line of the table: how often the first and the first three contain a right article."""
    def count(k: int, kind: str = "") -> int:
        return sum(bool(set(ids[:k]) & set(q["right"])) for ids, q in zip(found, QUESTIONS) if kind in ("", q["kind"]))

    parts = ", ".join(f"{kind} {count(1, kind)}/{sum(q['kind'] == kind for q in QUESTIONS)}" for kind in KINDS)
    print(f"{name:<22} первая верна {count(1)}/{len(QUESTIONS)} ({parts}), в первых трёх {count(3)}" + (f", {ms:.0f} мс" if ms else ""))
