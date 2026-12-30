"""Two saved runs of the same questions: what was repaired, what was broken, and the decision by the rules of E5.6.

Usage: uv run python P3/6/compare.py v3 v4 [test]      no model, a second
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import RUNS, load, questions  # noqa: E402

part = "test" if "test" in sys.argv else "dev"
old, new = (a for a in sys.argv[1:] if a != "test")
verdict, known = load(3).verdict, {q["id"]: q for q in questions()}
GOOD, HARM = {"right", "right_refusal"}, {"silent", "invented"}


def read(name: str) -> dict:
    return {r["id"]: r | {"verdict": verdict(known[r["id"]], r["outcome"])} for r in json.loads((RUNS / f"{name}_{part}.json").read_text(encoding="utf-8"))}


a, b = read(old), read(new)
if a.keys() != b.keys():
    raise SystemExit(f"Наборы разные: {len(a)} и {len(b)} вопросов. Доведи оба прогона до конца")
good = lambda run: {i for i, r in run.items() if r["verdict"] in GOOD}  # noqa: E731
harm = lambda run: {i for i, r in run.items() if r["verdict"] in HARM}  # noqa: E731
speed = lambda run: statistics.median(r["seconds"] for r in run.values())  # noqa: E731
fixed, broken = sorted(good(b) - good(a)), sorted(good(a) - good(b))
for title, ids in (("исправлено", fixed), ("сломано", broken)):
    print(f"{title}: {len(ids)}")
    for i in ids:
        print(f"   {i} {a[i]['verdict']} → {b[i]['verdict']}: {known[i]['q']}")
print(f"неверных чисел показано: {len(harm(a))} → {len(harm(b))}")
print(f"секунд на вопрос: {speed(a):.1f} → {speed(b):.1f}")
reasons = []
if not fixed and len(harm(b)) >= len(harm(a)):
    reasons.append("пользы не видно")
if len(broken) > len(fixed):
    reasons.append("сломано больше, чем исправлено")
if len(harm(b)) > len(harm(a)):
    reasons.append("неверных чисел стало больше")
if speed(b) > 1.3 * speed(a):
    reasons.append("медленнее больше чем в 1,3 раза: реши сам, стоит ли")
print("решение:", "ВЗЯТЬ" if not reasons else "НЕ БРАТЬ: " + "; ".join(reasons))
