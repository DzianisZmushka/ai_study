"""The table of experiments with the search, from the saved results of P2/run.py search. No model.

Usage: uv run python P2/5/table.py headings:naive hybrid:headings rerank:headings ... [test]      new:base
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import DATA, load  # noqa: E402

half, LIMIT_MS = "test" if "test" in sys.argv else "dev", 3000


def rows(version: str) -> list[dict]:
    return json.loads((DATA / "search" / f"{version}-{half}.json").read_text(encoding="utf-8"))


for pair in (a for a in sys.argv[1:] if a != "test"):
    new, base = pair.split(":")
    r = load("P2", 5).compare(rows(base), rows(new), 4, LIMIT_MS)
    kinds = {kind: f"{sum((x['place'] or 99) <= 4 for x in rows(new) if x['kind'] == kind)}/{sum(x['kind'] == kind for x in rows(new))}" for kind in dict.fromkeys(x["kind"] for x in rows(new))}
    print(f"{new} против {base}: в первых четырёх {r['hits']} из {r['of']}, изменение {r['change'] * 100:+.0f} пунктов (от {r['low'] * 100:+.0f} до {r['high'] * 100:+.0f}), "
          f"{r['ms']:.0f} мс → {r['decision']}\n   лучше факты {r['better']}, хуже {r['worse']}\n   {kinds}")
