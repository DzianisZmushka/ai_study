"""Brings the index in line with a folder: the plan, what a person must decide, the time. Changed texts need Ollama.

Usage: uv run python P2/7/update.py                    the folder of the course, the index of the version "rights"
       uv run python P2/7/update.py C:/path/to/folder  your copy: change rights, a text, delete a file and look at the plan
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from index import Index  # noqa: E402
from parts import DATA, HERE, READERS, embed, load  # noqa: E402
from pipeline import FIXES, _chunk  # noqa: E402

folder = Path(sys.argv[1]) if sys.argv[1:] else HERE / "docs"
result = load("P2", 2).load_corpus(folder, READERS)
docs = [d | FIXES.get(d["name"], {}) for d in result["docs"]]
for name, reason in result["problems"]:
    print(f"человеку: {name}: {reason}")
index = Index(DATA / "index-headings-rights.db", embed, _chunk("headings"), "qwen3-embedding / headings / v1")
started = time.perf_counter()
steps = index.sync(docs, load("P2", 7).plan)
print({step: names if step != "same" else len(names) for step, names in steps.items()})
print(f"{time.perf_counter() - started:.2f} с, кусков в индексе {len(index.pieces())}")
