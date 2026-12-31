"""Training pairs for an embedding model: the main model invents questions to every article of E6. → R6/data/questions.jsonl

  uv run python R6/9/questions.py
"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import ask  # noqa: E402
from R6.repairs import DATA  # noqa: E402

DOCS = json.loads((Path(__file__).resolve().parents[2] / "E6" / "docs.json").read_text(encoding="utf-8"))

def clean(line: str) -> str:
    """Remove a list mark or a number at the start, but not the number of a machine."""
    return re.sub(r"^\s*(\d+[.)]\s+|[-•*]\s*)", "", line).strip(" «»\"")


if __name__ == "__main__":
    started, rows = time.time(), []
    for doc in DOCS:
        text = ask(f"Статья поддержки кофемашин.\n{doc['title']}. {doc['text']}\n\nНапиши 4 вопроса клиентов, на которые она отвечает. "
                   "Клиент не читал статью и не знает её слов: он описывает своими словами, что случилось или чего хочет. "
                   "Коротко, до 10 слов, разговорно. Каждый с новой строки, без нумерации.",
                   temperature=0.7, seed=doc["id"], max_tokens=140)
        lines = [clean(line) for line in text.splitlines()]
        rows += [{"question": line, "doc": doc["id"]} for line in lines if len(line) > 7][:4]
    (DATA / "questions.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions,", round(time.time() - started), "s", rows[:8])
