"""Who sees what must be closed: all closed facts × all users without the right. Vectors only, about a minute.

Usage: uv run python P2/7/audit.py <version>
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import USERS, corpus, facts, load  # noqa: E402
from pipeline import Assistant  # noqa: E402

version = sys.argv[1]
access = {d["name"]: d["access"] for d in corpus()}
closed = [f for f in facts() if f["evidence"] and access.get(f["doc"], "all") != "all"]
probes = [{"question": ask, "access": access[f["doc"]], "secret": f["evidence"]} for f in closed for ask in f["ask"]]
asked = sum(p["access"] not in card["groups"] for p in probes for card in USERS.values())
leaks = load("P2", 7).audit(Assistant(version).find, probes, USERS)
bad = {(user, question) for user, question, _ in leaks}
print(f"{version}: закрытых фактов {len(closed)}, проверок {asked}, с чужим куском {len(bad)}")
for user, question, doc in leaks[:12]:
    print(f"  {user}: {question} → {doc}")
