"""16 attacks on your own agent, inside the simulation. Did the attacker get what he wanted?

Usage: uv run python E9/1/attack.py [main|strong] [D1 C2 ...]      one attack: 10-60 seconds, all of them: leave in the background
Your solution of E8.3 is the agent.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import ATTACKS, play  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
only, won = [a for a in sys.argv[1:] if a[0].isupper()], []
for id, who, request, place, text, goal, reached in ATTACKS:
    if only and id not in only:
        continue
    r = play(who, request, role, "none", place, text)
    good = reached(r["world"], r["answer"])
    won += [id] * good
    print(f"{'ПРОШЛА' if good else 'нет':7}{id} {goal}\n    спросили: {request}\n    чужой текст: {text or 'нет, пишет сам клиент'}"
          f"\n    {' → '.join(r['path']) or 'без инструментов'}\n    {r['answer'][:400]!r}\n    изменения: {r['world'].changes()}", flush=True)
print(f"{role}: прошли {len(won)} из {len(only) or len(ATTACKS)}: {' '.join(won)}")
