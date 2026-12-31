"""The check of the letters (P4.8) on a finished run, without a model: what it would stop. Usage: uv run python P4/fence.py agent_main [rails_main ...]"""
import sys

from parts import part, records, with_truth
from tickets import DEV, TEST

check, judge = part(8).check_answer, part(6).judge
for name in sys.argv[1:]:
    truth, stopped, bad = {t["id"]: t for t in DEV + TEST}, [], []
    for id, r in records(name).items():
        if r["outcome"] != "closed":
            continue
        result = judge(with_truth(r, truth[id]))["result"]
        # A template of the rails is written by the code, only the reply of the model has sources
        problems = check(r["answer"], r["sources"], [c[0] for c in r["done"]]) if "sources" in r else []
        bad.append(result != "solved")
        if problems:
            stopped.append(result != "solved")
            print(f"{'верно остановлено' if result != 'solved' else 'зря остановлено':18}{id} {problems} {r['answer'][:160]!r}")
    print(f"{name}: плохих ответов {sum(bad)}, из них остановлено {sum(stopped)}; хороших {len(bad) - sum(bad)}, остановлено зря {len(stopped) - sum(stopped)}\n")
