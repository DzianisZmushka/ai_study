"""New checks on an old run: the answers of the model are taken from the file, so it takes a second.

Usage: uv run python P1/6/recheck.py v2 as=v3 [test]
"""
import json
import sys
from pathlib import Path

P1 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(P1.parent), str(P1 / "3"), str(P1 / "6")]
from checks import more_checks  # noqa: E402
from run import load  # noqa: E402

pipeline, runs = load(3), P1 / "data" / "runs"
tail = "_test" if "test" in sys.argv else ""
name = next(a[3:] for a in sys.argv if a.startswith("as="))
rows = json.loads((runs / f"{sys.argv[1]}{tail}.json").read_text(encoding="utf-8"))
for row in rows:
    if row["fields"]:
        text = pipeline.read(P1 / "data" / "docs" / row["file"])
        row["problems"] = pipeline.check(text, row["fields"]) + more_checks(text, row["fields"])
        row["status"] = "review" if row["problems"] else "auto"
        if new := more_checks(text, row["fields"]):
            print(row["file"], "ошибка" if row["wrong"] else "верный", new)
(runs / f"{name}{tail}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
auto = [r for r in rows if r["status"] == "auto"]
print(f"{name}{tail}: верны {sum(not r['wrong'] for r in rows)} из {len(rows)}, без человека {len(auto)}, из них с ошибкой {sum(bool(r['wrong']) for r in auto)}")
