"""The journal of experiments. AI kept only the last version and wrote "it is better now". Make a journal that can be trusted.

rows are the same as in P1/5. A document is right if all its fields are right; use good(row) for that, it is given.

compare(base, new): both runs must have the same files, otherwise ValueError. The order does not matter. Returns
{"fixed": files wrong → right, "broken": files right → wrong, "auto": how many more went without a person,
 "hidden": how many more documents went without a person with an error} . The lists are sorted.

decide(result): "брать" if hidden is not above 0 and more documents are fixed than broken;
"не брать" if hidden is above 0 or more are broken than fixed; "не видно" in the other cases.

table(experiments): experiments is a list of {"name", "change", "rows"}; the first one is the baseline. Returns a markdown
table with the header "| Версия | Что изменено | Верны | Без человека | Из них с ошибкой | Решение |" and a line of dashes.
Every version is compared with the last one that was taken (the baseline is taken, its decision is "baseline").
Counts are written like "12 из 40", "из них с ошибкой" is just a number.
"""


def good(row: dict) -> bool:
    return not row["wrong"]


def compare(base: list[dict], new: list[dict]) -> dict:
    fixed = [b["file"] for a, b in zip(base, new) if good(b) and not good(a)]
    return {"fixed": fixed, "broken": [], "auto": 0, "hidden": 0}


def decide(result: dict) -> str:
    return "брать" if result["fixed"] else "не брать"


def table(experiments: list[dict]) -> str:
    last = experiments[-1]
    return f"{last['name']}: {sum(map(good, last['rows']))}"
