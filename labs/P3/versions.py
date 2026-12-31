"""The versions of the system, one change at a time. v1 is the baseline, each next one is the previous one plus one idea.

 v1  the schema of the dirty base → SQL
 v2  + the text of the error goes back to the model, once; safe_run of P3.5 instead of read_only of E7.11
 v3  + the meaning of the columns in words
 v4  + the mart instead of the dirty base (the words are shorter: the rules are inside)
 v5  + a way out: the model may answer ОТКАЗ
 v6  the model does not write SQL: it picks words from layer.json, the code writes SQL
 v7  v6 + the form has no year and month in filters: the period lives only in "from" and "to"
 v8  v7 + six solved examples
 v9  v8 + the code drops a filter with a value that is not in the question
"""
import copy
import json
import re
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

# --- v7: the prompt already asked not to write years and months into filters. Now the form does not allow it.
REQUEST_7 = copy.deepcopy(REQUEST)
REQUEST_7["properties"]["filters"]["items"]["properties"]["name"]["enum"] = [n for n in NAMES if n not in ("год", "месяц")]


# --- v8: solved examples. None of them is a question of the benchmark.
def example(metric, by=(), first="", last="", top=0, order="desc", **filters) -> str:
    items = [{"name": name.replace("_", " "), "value": value} for name, value in filters.items()]
    return json.dumps({"metric": metric, "by": list(by), "filters": items, "from": first, "to": last, "top": top, "order": order}, ensure_ascii=False)


EXAMPLES = [
    ("Сколько услуг оказали в апреле 2024?", example("услуги", first="2024-04", last="2024-04")),
    ("Выручка от пациентов с рекламы в Новосибирске за второе полугодие 2024", example("выручка", first="2024-07", last="2024-12", источник="реклама", город="Новосибирск")),
    ("Оплаты картой по месяцам", example("оплаты", ["месяц"], "2025-01", "2025-12", способ_оплаты="карта")),
    ("Пять врачей, у которых записи отменяли реже всего", example("отмены", ["врач"], "2025-01", "2025-12", 5, "asc")),
    ("Хорошо ли мы сработали?", example("не назван")),
    ("Сколько потратили на рекламу?", example("нет в данных")),
]

# --- v9: the filled form is a claim of the model. The code compares the filters with the question.
ALSO = {"Санкт-Петербург": ["питер", "спб"], "стоматолог": ["зубн", "стоматолог"], "врач УЗИ": ["узи"], "наличные": ["нал"], "Чистка зубов": ["чист"], "Лечение кариеса": ["кариес"]}


def named(value: str, question: str) -> bool:
    """Is the value in the question? The end of a Russian word changes, so the beginnings are compared: Озерки — "в Озерках"."""
    words, question = re.findall(r"\w+", value.lower()), question.lower()
    found = lambda start: re.search(rf"\b{re.escape(start)}", question)  # noqa: E731
    return bool(words) and all(found(w[:max(4, len(w) - 2)]) for w in words) or any(found(s) for s in ALSO.get(value, []))


def checked(filters: dict, question: str) -> dict:
    """Only the values that a person has named. An empty value is no filter."""
    kept = {name: [v for v in values if named(v, question)] for name, values in filters.items()}
    return {name: values for name, values in kept.items() if values}


def by_words(messages, model, run, check: bool = False) -> dict:
    text = model(messages)
    outcome = {"status": "refuse", "sql": "", "columns": [], "rows": [], "error": "", "reason": "", "text": text}
    request = json.loads(text)
    filters = {}
    for item in request["filters"]:
        filters.setdefault(item["name"], []).append(item["value"])
    request["filters"] = checked(filters, messages[-1]["content"]) if check else filters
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
    if name in ("v6", "v7", "v8", "v9"):
        file = mart()

        def run(sql, params):  # the SQL is ours, the file is only read
            db = sqlite3.connect(file.resolve().as_uri() + "?mode=ro", uri=True)
            cursor = db.execute(sql, params)
            result = [c[0] for c in cursor.description], cursor.fetchall()
            db.close()
            return result
        shape = {"type": "json_schema", "json_schema": {"name": "request", "strict": True, "schema": REQUEST if name == "v6" else REQUEST_7}}
        shown = [{"role": role, "content": text} for pair in EXAMPLES for role, text in zip(("user", "assistant"), pair)] if name in ("v8", "v9") else []
        return lambda question: by_words([{"role": "system", "content": WORDS}, *shown, {"role": "user", "content": question}],
                                         lambda m: model(m, response_format=shape), run, check=name == "v9")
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
