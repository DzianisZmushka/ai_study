"""AI wrote a check that the presale documents agree with each other. It says "no mismatches" and the numbers do not agree.

    python P5/4/task.py P5/4/example.json

Money is in thousands of roubles, except `rate`: roubles per person-day. The project is a dict with four parts:

estimate   rate, management (0.15 = 15% on top), equipment (total),
           works: list of {name, days: [O, M, P]},
           assumptions: list of {id, days}: extra person-days if the assumption is broken
economics  invest, monthly_cost, monthly_effect, effects: list of {name, money} per month,
           ramp: factors for the first months, e.g. [0.25, 0.5], then the full effect
risks      list of {id, damage, assumption}; `assumption` is an id from the estimate or None
proposal   low, high, ask, payback, stages: list of {name, low, high}

mismatches(project) returns a list of codes, in this order. Every check is made, one failure does not stop the others.

"price"    proposal low and high are not the computed range: E = (O + 4M + P) / 6, sigma = (P - O) / 6,
           low  = sum(E) * (1 + management) * rate + equipment,
           high = (sum(E) + 2 * sqrt(sum(sigma ** 2))) * (1 + management) * rate + equipment
"stages"   the sum of the stages is not proposal low or not proposal high
"ask"      ask is not the high price of the first stage
"invest"   economics.invest is not proposal.high: the economics must use the worse price
"effect"   monthly_effect is not the sum of effects
"payback"  proposal.payback is not the first month (from 1) when the accumulated result, investment included, is not
           negative, looking at 120 months. Use economics as written there. Running cost is paid from month 1.
           None means "never within 120 months". Compared exactly.
"risk:ID"  for each risk with an assumption, in the order of the list: there is no such assumption in the estimate,
           or damage is not assumption days * rate

Money numbers agree if they differ by no more than 1% of the larger one: documents round. The project is not changed.
"""
import json
import sys
from pathlib import Path


def close(a: float, b: float) -> bool:
    return abs(a - b) <= 500


def mismatches(project: dict) -> list[str]:
    estimate, economics = project["estimate"], project["economics"]
    risks, proposal = project["risks"], project["proposal"]
    factor = (1 + estimate["management"]) * estimate["rate"] / 1000

    expected = sum((o + 4 * m + p) / 6 for o, m, p in (w["days"] for w in estimate["works"]))
    if not close(proposal["low"], expected * factor + estimate["equipment"]):
        return ["price"]
    if not close(sum(s["high"] for s in proposal["stages"]), proposal["high"]):
        return ["stages"]

    found = []
    if not proposal["low"] <= economics["invest"] <= proposal["high"]:
        found.append("invest")
    if proposal["payback"] != round(economics["invest"] / economics["monthly_effect"]):
        found.append("payback")
    days = {a["id"]: a["days"] for a in estimate["assumptions"]}
    for risk in risks:
        if risk["assumption"] in days and not close(risk["damage"], days[risk["assumption"]] * estimate["rate"] / 1000):
            found.append(f"risk:{risk['id']}")
    return found


if __name__ == "__main__":
    found = mismatches(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print("\n".join(found) or "no mismatches")
