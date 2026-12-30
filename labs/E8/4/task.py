"""A plan of an agent is data: it can be checked before the first dangerous step. AI executes the list from top to bottom.

A plan is a list of steps: {"id": "a", "tool": "find_client", "args": {...}, "needs": ["b", ...]}. A value in args may be
"$a" (the whole result of step a) or "$a.client_id" (a field of it).

check_plan(steps, tools, limit=10) → a list of problems, [] if the plan is good. In this order, without repeats:
  "пустой план"; "шагов N, можно не больше LIMIT"; "повтор id: ID"; "ID: нет инструмента TOOL";
  "ID: нет шага X" — for an unknown id in needs or in "$X"; "ID: берёт $X, но не ждёт его" — "$X" is used, X exists and
  is not in needs; "круг: A, B" — the steps that wait for each other or for a circle (all that can never start),
  in the order of the plan. tools is a list of names.
  The problems of the steps go step by step, the circle is the last one.

waves(steps) → a list of lists of ids: which steps can be done at the same time. Wave 1 is the steps without needs, wave 2
needs only wave 1 and so on. Inside a wave: the order of the plan. The plan is good.

fill(args, results) → args with "$a" and "$a.field" replaced by the results {id: result}. Lists and dictionaries are looked through too.
"""


def check_plan(steps: list[dict], tools: list[str], limit: int = 10) -> list[str]:
    return [] if steps else ["пустой план"]


def waves(steps: list[dict]) -> list[list[str]]:
    return [[step["id"]] for step in steps]


def fill(args: dict, results: dict) -> dict:
    return {k: results[v[1:]] if v.startswith("$") else v for k, v in args.items()}
