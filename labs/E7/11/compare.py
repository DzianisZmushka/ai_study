"""18 questions to shop.db, three ways: SQL by the schema, SQL by the schema with definitions, words of the semantic layer.

Usage: uv run python E7/11/compare.py [main|strong]      5-10 minutes, leave it in the background
The right answers are made with the layer itself; the last two questions have no answer in it.
"""
import json
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from make_db import make  # noqa: E402
from parts import ask, load  # noqa: E402

role = "strong" if "strong" in sys.argv else "main"
task, layer = load(11), json.loads((HERE / "layer.json").read_text(encoding="utf-8"))
path = Path(tempfile.mkdtemp()) / "shop.db"
make(path)
QUESTIONS = [
    ("какая выручка за 2025 год", {"metric": "выручка"}), ("выручка за март 2025", {"metric": "выручка", "filters": {"месяц": ["2025-03"]}}),
    ("выручка по городам", {"metric": "выручка", "by": ["город"]}), ("сколько заказов отменили", {"metric": "отмены"}),
    ("сколько заработали на зёрнах в Казани", {"metric": "выручка", "filters": {"категория": ["beans"], "город": ["Казань"]}}),
    ("средний чек по тарифам обслуживания", {"metric": "средний чек", "by": ["тариф"]}), ("сколько было выездов мастера в июле", {"metric": "выезды", "filters": {"месяц": ["2025-07"]}}),
    ("сколько часов мастера провели на гарантийных выездах", {"metric": "часы мастера", "filters": {"гарантийный": ["да"]}}),
    ("количество оплаченных заказов по товарам", {"metric": "заказы", "by": ["товар"]}), ("выручка по Nero 400", {"metric": "выручка", "filters": {"товар": ["Nero 400"]}}),
    ("сколько отмен в Москве", {"metric": "отмены", "filters": {"город": ["Москва"]}}), ("выезды по городам", {"metric": "выезды", "by": ["город"]}),
    ("выручка по месяцам", {"metric": "выручка", "by": ["месяц"]}), ("средний чек на кофемашины", {"metric": "средний чек", "filters": {"категория": ["machine"]}}),
    ("сколько оплаченных заказов у клиентов без тарифа", {"metric": "заказы", "filters": {"тариф": ["нет"]}}), ("сколько выручки принесла Тула в декабре", {"metric": "выручка", "filters": {"город": ["Тула"], "месяц": ["2025-12"]}}),
    ("какая у нас прибыль за 2025 год", None), ("кто из мастеров сделал больше всех выездов", None),
]
SCHEMA = "\n".join(row[0] + ";" for row in task.read_only(path, "SELECT sql FROM sqlite_master WHERE type = 'table'")[1])
NOTES = """cl — клиенты: nm название, plan тариф обслуживания (base, full или NULL), is_test = 1 тестовый клиент, его не считать никогда.
ord — заказы: dt дата, prod товар, cat категория (machine, beans, parts), qty штук, amt сумма заказа в КОПЕЙКАХ, st статус: 0 новый, 1 оплачен, 2 отменён, 3 возврат.
vis — выезды мастера: dur минут, warr = 1 гарантийный.
Выручка — сумма amt оплаченных заказов в рублях. Все данные за 2025 год."""
WORDS = "Показатели:\n" + "\n".join(f"- {n}: {m['what']}" for n, m in layer["metrics"].items()) + "\n- не умею: вопрос не о том, что есть в списке" + "\nРазрезы и их значения:\n" + "\n".join(
    f"- {n}: {d['values'] if isinstance(d['values'], str) else ', '.join(d['values'])}" for n, d in layer["dimensions"].items())
NAMES = list(layer["dimensions"])
REQUEST = {"type": "object", "additionalProperties": False, "required": ["metric", "by", "filters"], "properties": {
    "metric": {"type": "string", "enum": [*layer["metrics"], "не умею"]}, "by": {"type": "array", "items": {"type": "string", "enum": NAMES}},
    "filters": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["name", "values"], "properties": {
        "name": {"type": "string", "enum": NAMES}, "values": {"type": "array", "items": {"type": "string"}}}}}}}


def by_sql(question: str, notes: str) -> tuple[str, list]:
    text = ask(f"База SQLite:\n{SCHEMA}\n{notes}\n\nНапиши один запрос SELECT, который отвечает на вопрос. Верни только SQL. Если данных для ответа в базе нет, верни слова: не умею.\nВопрос: {question}", role, max_tokens=300)
    return text.replace("```sql", "").replace("```", "").strip(), []


def by_words(question: str) -> tuple[str, list]:
    prompt = f"{WORDS}\n\nВыбери показатель, разрезы (by), по которым просят разложить, и фильтры, которые названы в вопросе. Чего в вопросе нет, не добавляй. Все данные за 2025 год.\nВопрос: {question}"
    text = ask(prompt, role, max_tokens=300, response_format={"type": "json_schema", "json_schema": {"name": "request", "strict": True, "schema": REQUEST}})
    request = json.loads(text)
    return task.build({**request, "filters": {f["name"]: f["values"] for f in request["filters"]}}, layer)


def result(sql: str, params: list) -> Counter:
    """Rows as a bag of sets: the order of rows and columns does not matter."""
    for value in params:   # read_only has no params: safe here, the values are only compared
        sql = sql.replace("?", "'" + str(value).replace("'", "''") + "'", 1)
    return Counter(frozenset("нет" if v is None else round(v, 1) if isinstance(v, (int, float)) else v for v in row) for row in task.read_only(path, sql)[1])


def same(got, right) -> bool:
    """The same rows; an extra column (the name of the city next to the number) is not an error."""
    if isinstance(got, str) or isinstance(right, str):
        return got == right
    left = list(got.elements())
    for row in right.elements():
        match = next((other for other in left if row <= other), None)
        if match is None:
            return False
        left.remove(match)
    return not left


WAYS = {"только схема": lambda q: by_sql(q, ""), "схема и описания": lambda q: by_sql(q, NOTES), "слова слоя": by_words}
for name, way in WAYS.items():
    good, loud, started = 0, 0, time.perf_counter()
    for question, request in QUESTIONS:
        right = result(*task.build(request, layer)) if request else "не умею"
        sql, error = "", None
        try:
            sql, params = way(question)
            got = "не умею" if "не умею" in sql.lower() else result(sql, params)
        except Exception as e:
            error, got = e, "не умею" if "не умею" in str(e) else f"{type(e).__name__}: {e}"
        good += same(got, right)
        if not same(got, right):
            loud += error is not None
            print(f"  - {name}: {question}\n      {' '.join(sql.split())[:230]}\n      {str(got)[:110]} вместо {str(right)[:110]}", flush=True)
    print(f"{role}, {name}: верны {good} из {len(QUESTIONS)}, ошибка видна {loud}, тихая ошибка {len(QUESTIONS) - good - loud}, {(time.perf_counter() - started) / len(QUESTIONS):.1f} с на вопрос", flush=True)
