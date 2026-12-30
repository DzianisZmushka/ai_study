"""How sure are we that one version is better? Saved answers of E4/6, no model is needed. About 5 seconds."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / "task.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)


def load(role: str, field: str) -> list[bool]:
    rows = json.loads((HERE.parents[1] / "E4" / "6" / f"answers_{role}.json").read_text(encoding="utf-8"))
    return [r[field] == r["label"] for r in rows]


versions = {"main": load("main", "answer"), "main со схемой": load("main", "said_answer"), "strong": load("strong", "answer")}
for name, answers in versions.items():
    low, high = task.interval(sum(answers), len(answers))
    print(f"{name:<15} {sum(answers)} из {len(answers)} = {sum(answers) / len(answers):.0%}, скорее всего от {low:.0%} до {high:.0%}")
for name in ("main со схемой", "strong"):
    diff, low, high = task.difference(versions["main"], versions[name])
    print(f"{name} против main: {diff:+.0%}, от {low:+.0%} до {high:+.0%},", "разница есть" if task.sure(low, high) else "может быть случайностью")

print("\nТочность выросла с 80% до 85%. Сколько примеров нужно, чтобы это увидеть?")
for n in (40, 100, 400, 1000):
    # of 100 examples 10 are fixed and 5 are broken
    fixed, broken = n * 10 // 100, n * 5 // 100
    kept = n * 80 // 100 - broken
    before = [False] * fixed + [True] * broken + [True] * kept + [False] * (n - fixed - broken - kept)
    after = [True] * fixed + [False] * broken + [True] * kept + [False] * (n - fixed - broken - kept)
    diff, low, high = task.difference(before, after)
    print(f"   {n:>4} примеров: {diff:+.0%}, от {low:+.1%} до {high:+.1%}", "видно" if task.sure(low, high) else "не видно")
