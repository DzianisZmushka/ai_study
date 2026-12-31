"""Causes of the failures of a saved run. The model is not needed.

Usage: uv run python P2/8/errors.py <version> [test]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import DATA, USERS, corpus, facts, is_right, leaked, load, plain  # noqa: E402
from pipeline import Assistant  # noqa: E402

version, half = sys.argv[1], "test" if "test" in sys.argv else "dev"
journal, assistant, docs = load("P2", 4).Journal(DATA / "journal.db"), Assistant(version), corpus()
rows, texts = [], {}
for fact in facts(half):
    question, sees = fact["ask"][fact["id"] % 4], USERS[fact["user"]]["groups"]
    saved = journal.get(version, fact["user"], question)
    if saved is None:
        print("нет в журнале:", question)
        continue
    rows.append({"fact": fact["id"], "right": is_right(fact, saved["answer"]), "show": saved["show"], "leak": leaked(fact, saved["answer"]),
                 "evidence": plain(fact["evidence"]) if fact["must"] else None, "docs": [plain(d["text"]) for d in docs if d["access"] in sees],
                 "pieces": [plain(p["text"]) for p in assistant.pieces if p["access"] in sees], "prompt": plain(saved["prompt"])})
    texts[fact["id"]] = f"{question} → {' '.join(saved['answer'].split())[:220]} | верно: {fact['answer'] or 'отказ'} | {saved['reason'] or 'показан'}"
for group in load("P2", 8).table(rows):
    print(f"\n{group['cause']}: {group['n']}, пользователь увидел {group['shown']}")
    for number in group["facts"]:
        print(f"  {number}: {texts[number]}")
