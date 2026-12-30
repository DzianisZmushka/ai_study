"""How different are synthetic messages? Three sets of R6/data side by side, no model needed.

  uv run python R6/8/look.py
"""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R6.repairs import UNITS, load  # noqa: E402


def words(text: str) -> list[str]:
    return re.findall(r"[а-яёa-z]+|\d+", text.lower())


def mask(text: str) -> str:
    return " ".join("#" if w.isdigit() else w for w in words(text))


def runs(text: str, n: int) -> set[tuple[str, ...]]:
    w = words(text)
    return {tuple(w[i : i + n]) for i in range(len(w) - n + 1)}


test = load("test")
exam = set().union(*(runs(r["text"], 4) for r in test))
teacher = {r["text"]: r for r in load("teacher")}
print(f"{'':<10} rows  copies  after masking numbers  words: median  different per 500  repeated 3-word pieces  share 4 words with the test")
for name in ("train", "naive", "seeded", "test"):
    texts = [r["text"] for r in load(name)][:120 if name != "test" else None]
    pieces = Counter(p for t in texts for p in runs(t, 3))
    stream = [w for t in texts for w in words(t)][:500]
    lengths = sorted(len(words(t)) for t in texts)
    leaks = 0 if name == "test" else sum(bool(runs(t, 4) & exam) for t in texts)
    print(f"{name:<10} {len(texts):>4}  {len(texts) - len(set(texts)):>6}  {len(texts) - len({mask(t) for t in texts}):>21}"
          f"  {lengths[len(lengths) // 2]:>13}  {len(set(stream)):>17}  {sum(c for c in pieces.values() if c > 1) / sum(pieces.values()):>21.0%}  {leaks:>6}")

seeded = load("seeded")
lost = [r for r in seeded if re.search(r"\d+", r["card"])[0] not in words(r["text"])]
print(f"\nseeded: the number of the machine is not in the text: {len(lost)} of {len(seeded)}")
for r in lost[:5]:
    print("  ", r["card"], "|", r["text"])
doubt = []
for r in seeded:
    probs = teacher[r["text"]]["probs"]
    said = UNITS[max(range(6), key=probs.__getitem__)]
    if said != r["card"].split(" | ")[1]:
        doubt.append((r["card"], said, round(max(probs), 2), r["text"]))
print(f"seeded: a second look names another unit: {len(doubt)} of {len(seeded)}")
for d in doubt[:12]:
    print("  ", d)
