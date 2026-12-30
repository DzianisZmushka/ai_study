"""Checks the right answers of the benchmark: each one is counted twice, by SQL over the views and by plain Python over the raw tables.

Usage: uv run python P3/3/verify.py [write]      a second, no model
With "write" the answers go to questions.json. Add your own question with "request" (words of layer.json) or "sql" (over the views)
and run it. Python cannot check your own "sql": count it by hand and compare.
"""
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import LAYER, P3, clean, load, questions, raw  # noqa: E402

SPEC = {"терапевт": "терапевт", "хирург": "хирург", "кардиолог": "кардиолог", "стоматолог": "стоматолог", "зубной": "стоматолог", "врач узи": "врач УЗИ", "узи": "врач УЗИ"}


def facts(path: Path) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    """The same meaning as the views, but without SQL: visits, services, payments, plan as lists of dicts."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    table = {name: [dict(r) for r in db.execute(f"SELECT * FROM {name}")] for name in ("branch", "doc", "pat", "svc", "visit", "visit_svc", "pay", "plan")}
    db.close()
    branch, doc, pat, svc = ({r["id"]: r for r in table[name]} for name in ("branch", "doc", "pat", "svc"))

    def when(ts: str, zone: int) -> dict:
        t = datetime.strptime(ts, "%Y-%m-%d %H:%M") + timedelta(hours=zone)
        return {"day": f"{t:%Y-%m-%d}", "месяц": f"{t:%Y-%m}", "год": f"{t:%Y}", "час": t.hour}

    visits, services, payments = {}, [], []
    for v in table["visit"]:
        patient, place, doctor = pat[v["pat_id"]], branch[v["br_id"]], doc[v["doc_id"]]
        if v["deleted_at"] or patient["is_test"]:
            continue
        main = pat[patient["merged_to"] or patient["id"]]
        visits[v["id"]] = when(v["ts"], place["tz"]) | {
            "филиал": place["nm"], "город": place["city"], "врач": doctor["nm"], "специальность": SPEC[doctor["spec"].strip().lower()], "источник": main["src"],
            "patient": main["id"], "status": v["st"], "zone": place["tz"], "revenue": 0}
    for s in table["visit_svc"]:
        visit = visits.get(s["visit_id"])
        if visit and visit["status"] == 1:
            visit["revenue"] += s["amt"]
            services.append(visit | {"услуга": svc[s["svc_id"]]["nm"], "группа услуг": svc[s["svc_id"]]["grp"], "qty": s["qty"], "revenue": s["amt"]})
    seen = set()
    for p in table["pay"]:
        visit = visits.get(p["visit_id"])
        if visit and p["ext_id"] not in seen:
            payments.append(visit | when(p["ts"], visit["zone"]) | {"способ оплаты": {"card": "карта", "cash": "наличные", "ins": "страховая"}[p["kind"]], "amount": p["amt"]})
        seen.add(p["ext_id"])
    plan = [{"филиал": branch[p["br_id"]]["nm"], "город": branch[p["br_id"]]["city"], "месяц": p["month"], "год": p["month"][:4], "plan": p["amt"] * 1000} for p in table["plan"]]
    return list(visits.values()), services, payments, plan


def count(request: dict, visits, services, payments, plan) -> list[list]:
    metric, by, filters = request["metric"], request.get("by") or [], request.get("filters") or {}
    done = [v for v in visits if v["status"] == 1]
    need = {*by, *filters}
    source = {"выручка": services if need & {"услуга", "группа услуг"} else visits, "оплаты": payments, "приёмы": done, "неявки": [v for v in visits if v["status"] == 2],
              "отмены": [v for v in visits if v["status"] == 3], "доля неявок": [v for v in visits if v["status"] in (1, 2)], "пациенты": done, "средний чек": done,
              "услуги": services, "план": plan}[metric]
    formula = {"выручка": lambda r: sum(x["revenue"] for x in r) / 100, "оплаты": lambda r: sum(x["amount"] for x in r), "приёмы": len, "неявки": len, "отмены": len,
               "доля неявок": lambda r: 100 * sum(x["status"] == 2 for x in r) / len(r), "пациенты": lambda r: len({x["patient"] for x in r}),
               "средний чек": lambda r: sum(x["revenue"] for x in r) / 100 / len(r), "услуги": lambda r: sum(x["qty"] for x in r), "план": lambda r: sum(x["plan"] for x in r)}[metric]
    groups, (first, last) = defaultdict(list), LAYER["period"]
    for row in source:
        if (request.get("from") or first) <= row["месяц"] <= (request.get("to") or last) and all(row[name] in values for name, values in filters.items()):
            groups[tuple(row[name] for name in by)].append(row)
    rows = [[*key, formula(part)] for key, part in groups.items()]
    if request.get("top"):
        rows = sorted(rows, key=lambda r: r[-1], reverse=request.get("order") != "asc")[:request["top"]]
    return rows


def other(visits, services, payments, plan) -> dict:
    """Questions that the layer cannot express, by the beginning of the text."""
    done = [v for v in visits if v["status"] == 1]
    now, before = [v for v in done if v["год"] == "2025"], [v for v in done if v["год"] == "2024"]
    money = lambda rows: sum(v["revenue"] for v in rows) / 100  # noqa: E731
    people, days = Counter(v["patient"] for v in now), Counter(v["day"] for v in now)
    earned, planned, months, month_plan = Counter(), Counter(), Counter(), Counter()
    for v in now:
        earned[v["филиал"]] += v["revenue"] / 100
        months[v["месяц"]] += v["revenue"] / 100
    for p in plan:
        if p["год"] == "2025":
            planned[p["филиал"]] += p["plan"]
            month_plan[p["месяц"]] += p["plan"]
    income = Counter()
    for v in now:
        income[v["day"]] += v["revenue"] / 100
    return {
        "На сколько процентов выручка": [[100 * money(now) / money(before) - 100]],
        "На сколько процентов выполнен план": [[100 * money(now) / sum(planned.values())]],
        "Какую долю выручки": [[100 * money([s for s in services if s["год"] == "2025" and s["группа услуг"] == "стоматология"]) / money(now)]],
        "Сколько пациентов были на приёме и": [[len(set(people) & {v["patient"] for v in before})]],
        "Сколько пациентов пришли": [[sum(n >= 3 for n in people.values())]],
        "Сколько приёмов в среднем": [[len(now) / len(people)]],
        "Сколько приёмов 2025 года были": [[sum(v["час"] < 6 for v in now)]],
        "Сколько приёмов 2025 года стоили": [[sum(v["revenue"] > 700_000 for v in now)]],
        "В какой день 2025 года было": [[min(days, key=lambda d: (-days[d], d)), max(days.values())]],
        "В какой день 2025 года выручка": [list(max(income.items(), key=lambda p: p[1]))],
        "Какие филиалы не выполнили": [[b] for b in planned if earned[b] < planned[b]],
        "Сколько месяцев": [[sum(months[m] < month_plan[m] for m in month_plan)]]}


if __name__ == "__main__":
    build, same = load(6, "solution").build, load(3, "solution").same
    db, tables, all_questions = clean(), facts(raw()), questions()
    special, bad, single = other(*tables), 0, 0
    for q in all_questions:
        if q["kind"] != "answer":
            continue
        sql, params = build(q["request"], LAYER) if q.get("request") else (q["sql"], [])
        rows = [list(r) for r in db.execute(sql, params)]
        check = count(q["request"], *tables) if q.get("request") else next((v for k, v in special.items() if q["q"].startswith(k)), None)
        single += check is None
        if check is not None and not same(check, rows):
            bad += 1
            print(f"{q['id']} {q['q']}\n   SQL:    {rows[:4]}\n   Python: {check[:4]}")
        # "columns": 1 means that a name is enough: "which branch is the last" may be answered without the number
        q["truth"] = [[round(x, 4) if isinstance(x, float) else x for x in row[:q.get("columns")]] for row in rows]
    db.close()
    answers = sum(q["kind"] == "answer" for q in all_questions)
    print(f"ответов {answers}, посчитаны двумя способами {answers - single}, разошлись {bad}")
    if "write" in sys.argv and not bad:
        (P3 / "questions.json").write_text("[\n" + ",\n".join(json.dumps(q, ensure_ascii=False) for q in all_questions) + "\n]\n", encoding="utf-8")
        print("questions.json записан")
