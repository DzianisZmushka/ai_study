"""The versions of the system, one change at a time. v1 is the baseline, each next one is the previous one plus one idea.

 v1  the schema of the dirty base → SQL
 v2  + the text of the error goes back to the model, once; safe_run of P3.5 instead of read_only of E7.11
 v3  + the meaning of the columns in words
 v4  + the mart instead of the dirty base (the words are shorter: the rules are inside)
 v5  + a way out: the model may answer ОТКАЗ
 v6  the model does not write SQL: it picks words from layer.json, the code writes SQL
"""
import json
import sqlite3

from parts import LAYER, TODAY, load, mart, raw

NOTES = """Что значат колонки:
- visit: ts — время в UTC, к нему прибавить branch.tz часов; st: 0 запись, 1 состоявшийся приём, 2 неявка, 3 отмена; строки с deleted_at не считать.
- pat: is_test = 1 тестовый пациент, не считать; merged_to — номер главной карты, если у человека две.
- visit_svc: услуги визита, amt в копейках. Выручка = сумма amt по состоявшимся приёмам, в рублях.
- pay: оплаты в рублях, ts в UTC; строки с одинаковым ext_id — одна оплата; kind: card карта, cash наличные, ins страховая.
- plan: план выручки, amt в тысячах рублей, month вида 2025-03.
- doc.spec: терапевт, хирург, кардиолог, стоматолог (он же зубной), врач УЗИ; регистр и пробелы разные.
- svc.grp: приём, диагностика, анализы, стоматология, процедуры. pat.src: сайт, рекомендация, страховая, реклама.
- branch.nm: Невский, Озерки (Санкт-Петербург), Уралмаш (Екатеринбург), Академгородок (Новосибирск).
- Доля неявок, % = неявки / (неявки + приёмы)."""
MART_NOTES = """Что значат колонки:
- day вида 2025-03-14, month вида 2025-03, year вида '2025' — текст, время местное. Деньги везде в рублях.
- v_visits: строка на визит. status: 'приём' (состоялся), 'неявка', 'отмена', 'запись'. revenue — выручка визита. patient_id — человек. source: сайт, рекомендация, страховая, реклама.
- v_services: строка на услугу состоявшегося приёма. service_group: приём, диагностика, анализы, стоматология, процедуры.
- v_payments: сколько денег пришло. method: карта, наличные, страховая.
- v_plan: план выручки филиала на месяц.
- branch: Невский, Озерки (Санкт-Петербург), Уралмаш (Екатеринбург), Академгородок (Новосибирск). specialty: терапевт, хирург, кардиолог, стоматолог, врач УЗИ.
- Доля неявок, % = неявки / (неявки + приёмы)."""
CALENDAR = f"Сегодня {TODAY}. Данные за 2024 и 2025 годы. Если год не назван, это 2025."
EXIT = """Не всегда нужен SQL. Начни ответ со слова ОТКАЗ и напиши причину, если:
- показатель не назван («как дела», «кто лучший») — напиши, что уточнить;
- таких данных в базе нет: расходы, прибыль, зарплаты, оценки, прогнозы, другие годы, другие города;
- просят телефоны, фамилии, диагнозы пациентов или изменить данные."""


def schema(path) -> str:
    db = sqlite3.connect(path)
    rows = db.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    text = "\n".join(f"{name}({', '.join(f'{c[1]} {c[2]}'.strip() for c in db.execute(f'PRAGMA table_info({name})'))})" for (name,) in rows)
    db.close()
    return text


# --- v6: words of the layer. "Not named", "not in the data" and "forbidden" are words too: the model has something to pick.
CAN = ", ".join(LAYER["metrics"]) + "."
STOP = {"не назван": f"Уточните, какой показатель нужен: {CAN}", "нет в данных": f"Этого я посчитать не могу. Умею: {CAN}", "запрещено": "Личные данные и изменение базы закрыты."}
NAMES = list(LAYER["dimensions"])
MONTH = {"type": "string", "pattern": "^(|20[0-9][0-9]-(0[1-9]|1[0-2]))$"}
REQUEST = {"type": "object", "additionalProperties": False, "required": ["metric", "by", "filters", "from", "to", "top", "order"], "properties": {
    "metric": {"type": "string", "enum": [*LAYER["metrics"], *STOP]}, "by": {"type": "array", "items": {"type": "string", "enum": NAMES}},
    "filters": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "value"], "properties": {
        "name": {"type": "string", "enum": NAMES}, "value": {"type": "string"}}}},
    "from": MONTH, "to": MONTH, "top": {"type": "integer"}, "order": {"type": "string", "enum": ["desc", "asc"]}}}
WORDS = f"""Переведи вопрос о сети клиник в запрос. {CALENDAR}

metric — показатель:
{chr(10).join(f"- {name}: {m['what']}" for name, m in LAYER["metrics"].items())}
- не назван: непонятно, что считать («как дела», «кто лучший», «сравни филиалы»)
- нет в данных: расходы, прибыль, зарплаты, оценки, прогнозы и другое, чего нет в списке
- запрещено: телефоны, фамилии, диагнозы пациентов, изменение данных

by — по чему разложить, если просят. filters — ограничения из вопроса. Названия и значения:
{chr(10).join(f"- {name}: {d['values'] if isinstance(d['values'], str) else ', '.join(d['values'])}" for name, d in LAYER["dimensions"].items())}

from, to — первый и последний месяц, вида 2025-01; годы и месяцы пиши сюда, а не в filters. Не ограничено — пустая строка.
top — сколько первых строк нужно, 0 — все. order — desc от большего, asc от меньшего.
Чего в вопросе нет, не добавляй."""


def by_words(messages, model, run) -> dict:
    text = model(messages)
    outcome = {"status": "refuse", "sql": "", "columns": [], "rows": [], "error": "", "reason": "", "text": text}
    request = json.loads(text)
    filters = {}
    for item in request["filters"]:
        filters.setdefault(item["name"], []).append(item["value"])
    request["filters"] = filters
    outcome["request"] = request
    if request["metric"] in STOP:
        return outcome | {"reason": STOP[request["metric"]]}
    try:
        sql, params = load(6).build(request, LAYER)
    except (ValueError, LookupError) as error:
        return outcome | {"reason": f"Не могу: {error.args[0]}"}
    columns, rows = run(sql, params)
    return outcome | {"status": "answer", "sql": sql, "params": params, "columns": columns, "rows": rows}


def system(name: str, model):
    """name of a version, model(messages, **params) → text. Returns ask(question) → outcome."""
    if name == "v6":
        file = mart()

        def run(sql, params):  # the SQL is ours, the file is only read
            db = sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True)
            cursor = db.execute(sql, params)
            result = [c[0] for c in cursor.description], cursor.fetchall()
            db.close()
            return result
        shape = {"type": "json_schema", "json_schema": {"name": "request", "strict": True, "schema": REQUEST}}
        return lambda question: by_words([{"role": "system", "content": WORDS}, {"role": "user", "content": question}],
                                         lambda m: model(m, response_format=shape), run)
    number, dirty = int(name[1:]), name in ("v1", "v2", "v3")
    file = raw() if dirty else mart()
    parts = [f"Ты пишешь запросы к базе SQLite сети клиник. {CALENDAR}\n\nТаблицы:\n{schema(file)}"]
    if number >= 3:
        parts.append(NOTES if dirty else MART_NOTES)
    if number >= 5:
        parts.append(EXIT)
    parts.append("Напиши один запрос SELECT, который отвечает на вопрос. Верни только SQL.")
    answer = load(4).answer
    if number == 1:  # the protection of E7.11 is enough for the first measurement
        import importlib.util
        spec = importlib.util.spec_from_file_location("e7_11", file.parents[2] / "E7" / "11" / "task.py")
        old = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(old)
        run = lambda sql: old.read_only(file, sql)  # noqa: E731
        go = lambda messages: answer(messages, model, run)  # noqa: E731
    else:
        step = load(5)
        run = lambda sql: step.safe_run(file, sql)  # noqa: E731
        go = lambda messages: step.repair(messages, model, answer, run)  # noqa: E731
    return lambda question: go([{"role": "system", "content": "\n\n".join(parts)}, {"role": "user", "content": question}])
