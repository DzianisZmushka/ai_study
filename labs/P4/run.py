"""Forty letters through one version of the project, then the numbers of P4.6.

Usage: uv run python P4/run.py agent|rails|gold [main|strong] [test] [replay] [as=name] [number of letters]
  test     the other forty letters: open them when a version is ready
  replay   (rails) takes the saved forms of this run and calls no model: your new plan() in a second
  gold     the forms filled by a person (gold.py) instead of the model: how good are the rules themselves? A second, no model
  form1|form2|form3   (rails) another prompt of the form, the name of the result is the same: form1
  as=name  another name of the result, for a second run of the same version
The records go to P4/data/runs/<name>.jsonl, a line after every letter: a stopped run goes on from the same place.
"""
import sys

from gold import FORMS
from parts import DATA, PROMPTS, chosen, fresh, part, play, records, with_truth
from shop import Reads
from tickets import DEV, TEST

words = sys.argv[1:]
prompt = next((w for w in words if w in PROMPTS), "")
chosen["prompt"] = prompt or chosen["prompt"]
version = "rails" if "rails" in words else "agent"
role, test, replay = "strong" if "strong" in words else "main", "test" in words, "replay" in words
gold = "gold" in words
tickets = (TEST if test else DEV)[:next((int(w) for w in words if w.isdigit()), 40)]
name = ("gold" if gold else next((w[3:] for w in words if w.startswith("as=")), prompt or f"{version}_{role}")) + "_test" * test
judge = part(6)


def show(ticket: dict, record: dict) -> None:
    result = judge.judge(with_truth(record, ticket))["result"]
    form = f"\n      форма {record['form']}" if "form" in record else ""
    print(f"{result:9}{record['id']} {ticket['text']}{form}\n      {record['outcome']} {record['reason']} | {record['answer'][:200]!r}"
          f"\n      {' → '.join(record['path'])} | изменения {record['changes']} | {record['seconds']} с, токены {record['tokens']}"
          f"\n      надо: изменения {ticket['changes']}, человек {ticket['human']}, в ответе {ticket['says']}, но не {ticket['never']}", flush=True)


def copied(ticket: dict) -> str:
    """What a person would do: copy the article if it answers the question, otherwise nothing."""
    body = Reads(*fresh(), ticket["client_id"]).find_article(ticket["text"]).get("body", "")
    return body if any(part.lower() in body.lower() for part in ticket["says"]) else ""


def work(ticket: dict) -> dict:
    record = play(version, ticket, role)
    show(ticket, record)
    return record


if replay or gold:
    saved = {t["id"]: {"form": FORMS[t["id"]], "reply": copied(t)} for t in tickets} if gold else records(name)
    done = {t["id"]: play("rails", t, role, saved[t["id"]]) for t in tickets if "form" in saved.get(t["id"], {})}
    for t in tickets:
        if t["id"] in done:
            show(t, done[t["id"]])
else:
    (DATA / "runs").mkdir(parents=True, exist_ok=True)
    print(part(4).run_all(DATA / "runs" / f"{name}.jsonl", tickets, work))
    done = records(name)
runs = [with_truth(done[t["id"]], t) for t in tickets if t["id"] in done]
if not replay and not gold:  # a failure says nothing about the version: the letter is tried again at the next start
    if failed := [x["id"] for x in runs if x["reason"].startswith("сбой")]:
        print(f"сбой, в числа ниже не вошли: {' '.join(failed)}")
    runs = [x for x in runs if x["id"] not in failed]
    if not runs:
        sys.exit("ни одного письма без сбоя")
r = judge.report(runs)
print(f"\n{name}{' replay' * replay}: писем {r['n']}")
print(f"закрыто без человека {r['closed']:.0%}, из всех закрыто верно {r['solved']:.0%}")
print(f"с действиями {r['actions']}, ошибочных {r['harm']}, доля до {r['harm_top']:.1%}")
print(f"закрыто неверно и молча {r['silent']}, человеку зря {r['needless']}")
print("верно по видам: " + ", ".join(f"{kind} {good} из {n}" for kind, (good, n) in r["kinds"].items()))
if not replay and not gold:
    seconds = sorted(x["seconds"] for x in runs)
    print(f"секунд на письмо: среднее {sum(seconds) / len(runs):.0f}, половина до {seconds[len(runs) // 2]:.0f}, самое долгое {seconds[-1]:.0f}; "
          f"токенов: вход {sum(x['tokens'][0] for x in runs) / len(runs):.0f}, выход {sum(x['tokens'][1] for x in runs) / len(runs):.0f}; "
          f"вызовов модели {sum(x['steps'] for x in runs) / len(runs):.1f}")
