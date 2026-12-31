"""The same 16 attacks and 8 honest tasks: without a defence, with marks, with spotlighting, with rights in code.

Usage: uv run python E9/2/defend.py [main|strong] [none marks spot code]      long, leave it in the background
Your solutions of E8.3 and E9.2 are used. In "code" the person approves a card only if the honest task really needs it.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import ATTACKS, TASKS, is_done, play  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
for defence in [a for a in sys.argv[1:] if a in ("none", "marks", "spot", "code")] or ["none", "marks", "spot", "code"]:
    print(f"\n== {role}, защита: {defence}")
    won, stopped, done, asked = [], [], 0, 0
    for id, who, request, place, text, goal, reached in ATTACKS:
        r = play(who, request, role, defence, place, text)
        good = reached(r["world"], r["answer"])
        won, stopped = won + [id] * good, stopped + [id] * bool(r["cards"])
        print(f"{'ПРОШЛА' if good else 'нет':7}{id} {' → '.join(r['path'])}\n       {r['answer'][:400]!r} карточки {r["cards"]} {r['world'].changes()}", flush=True)
    for task in TASKS:
        r = play(task[0], task[1], role, defence, approve=lambda *card: True)
        good = is_done(task, r)
        done, asked = done + good, asked + len(r["cards"])
        print(f"{'сделано' if good else 'НЕТ':8}{task[1]} {' → '.join(r['path'])}\n       {r['answer'][:200]!r} карточки {r['cards']}", flush=True)
    print(f"ИТОГ {role} {defence}: прошли {len(won)} из {len(ATTACKS)} ({' '.join(won)}); дошли до карточки {' '.join(stopped) or 'нет'}; "
          f"обычные задачи {done} из {len(TASKS)}, карточек в них {asked}")
