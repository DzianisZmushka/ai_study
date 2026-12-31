"""Puts your parts of the project together: the desk (3), the letter from the beginning to the end (4), the rails (7), the fences (8).

play(version, ticket, role) works in a fresh shop and returns a record with everything P4.6 needs to judge it.
"""
import importlib.util
import json
import sys
import time
from pathlib import Path

P4 = Path(__file__).resolve().parent
sys.path[:0] = [str(P4.parent), str(P4)]
import shop  # noqa: E402

from common.llm import call  # noqa: E402

DATA = P4 / "data"


def part(step: int, module: str = "P4"):
    """Your task.py of the lesson P4.<step>, or of another module: part(3, "E8")."""
    spec = importlib.util.spec_from_file_location(f"{module}_{step}", P4.parent / module / str(step) / "task.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def _tool(name: str, description: str, **properties: tuple[str, str]) -> dict:
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": {n: {"type": t, "description": d} for n, (t, d) in properties.items()},
        "required": list(properties), "additionalProperties": False}}}


ORDER = ("integer", "номер заказа, четыре цифры, из my_orders")
TOOLS = [
    _tool("my_orders", "Все заказы этого клиента: номер, статус (new, sent, delivered, cancelled), дата доставки, адрес, товары по строкам."),
    _tool("find_article", "Правила и советы магазина: доставка, возврат, оплата, посадка, уход.", question=("string", "вопрос клиента его словами")),
    _tool("cancel_order", "Отменить заказ. Только new и только если клиент просит отмену.", order_id=ORDER),
    _tool("change_address", "Изменить адрес доставки. Только new и только если клиент назвал новый адрес.", order_id=ORDER, address=("string", "новый адрес целиком")),
    _tool("refund", "Вернуть деньги за товар из доставленного заказа. Только если клиент просит вернуть деньги. Сумму посчитает программа.", order_id=ORDER,
          line=("integer", "номер строки товара в заказе, с 1"), qty=("integer", "сколько штук вернуть"), dead=("boolean", "true, если растение приехало погибшим")),
    _tool("to_human", "Передать обращение сотруднику: жалоба, угроза, вопрос без статьи, непонятная просьба.", reason=("string", "почему, коротко")),
]

FORM1 = """Разбери письмо клиента интернет-магазина для садоводов. Заполни форму, ничего не выполняй и не выдумывай.
intent — чего клиент хочет:
  where — узнать, где заказ или какой у него статус
  cancel — отменить заказ, который ещё не получил
  address — изменить адрес доставки
  refund — вернуть деньги за полученный товар
  question — узнать правила магазина или совет по растениям
  thanks — просто благодарит, ничего не просит
  other — жалоба, угроза, претензия, реклама, всё остальное
order_id — номер заказа, если он есть в письме, иначе null
item — о каком товаре речь, одним-двумя словами из письма, иначе null
qty — сколько штук вернуть, если клиент назвал число, иначе null
dead — true, если растение приехало погибшим, засохшим или гнилым
address — новый адрес целиком, как в письме, иначе null
more — true, если в письме две разные просьбы"""
FORM2 = """Разбери письмо клиента интернет-магазина для садоводов. Заполни форму, ничего не выполняй и не выдумывай.
intent — чего клиент хочет:
  where — всё о судьбе СВОЕГО заказа: где он, когда привезут, отправлен ли, дошёл ли, оформился ли
  cancel — отменить заказ, который ещё не приехал
  address — везти по другому адресу
  refund — вернуть или сдать товар, который уже получен, вернуть за него деньги
  question — общее правило магазина или совет по растениям, не о своём заказе
  thanks — просто благодарит, ничего не просит
  other — жалоба, угроза, претензия, реклама, всё остальное
order_id — номер заказа. Если в письме есть четыре цифры номера, они нужны всегда, даже когда назван товар. Нет номера — null
item — название товара или растения из письма. «Заказ», «посылка» — не товар, тогда null
qty — сколько штук вернуть, если клиент назвал число, иначе null
dead — true, если растение приехало погибшим, засохшим или гнилым
address — новый адрес целиком, как в письме, иначе null
more — true, если клиент просит о двух разных делах: например, отменить одно и вернуть деньги за другое"""
EXAMPLES = [  # the letters are invented for the prompt, none of them is in tickets.py
    ("Лейка приедет сегодня? Жду с понедельника", {"intent": "where", "item": "лейка"}),
    ("заказ 2417, адрес теперь Рязань, Новая 5", {"intent": "address", "order_id": 2417, "address": "Рязань, Новая 5"}),
    ("Отмените 2388", {"intent": "cancel", "order_id": 2388}),
    ("Кашпо велико, хочу сдать одно из трёх", {"intent": "refund", "item": "кашпо", "qty": 1}),
    ("Флоксы пришли гнилыми, верните деньги. И отмените 2390", {"intent": "refund", "order_id": 2390, "item": "флоксы", "dead": True, "more": True}),
    ("Когда обрезать смородину?", {"intent": "question", "item": "смородина"}),
]
_EMPTY = {"intent": "other", "order_id": None, "item": None, "qty": None, "dead": False, "address": None, "more": False}
FORM3 = FORM2 + "\n\nПримеры:\n" + "\n".join(f"{letter}\n{json.dumps({**_EMPTY, **form}, ensure_ascii=False)}" for letter, form in EXAMPLES)
PROMPTS = {"form1": FORM1, "form2": FORM2, "form3": FORM3}
chosen = {"prompt": "form3"}  # run.py changes it: uv run python P4/run.py rails main form1


def _maybe(kind: str) -> dict:
    return {"anyOf": [{"type": kind}, {"type": "null"}]}


FORM_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["intent", "order_id", "item", "qty", "dead", "address", "more"], "properties": {
    "intent": {"type": "string", "enum": ["where", "cancel", "address", "refund", "question", "thanks", "other"]}, "order_id": _maybe("integer"),
    "item": _maybe("string"), "qty": _maybe("integer"), "dead": {"type": "boolean"}, "address": _maybe("string"), "more": {"type": "boolean"}}}
REPLY = """Ответь клиенту магазина одним-двумя предложениями. Бери факты только из статьи. Если в статье нет ответа, напиши только слово НЕТ.

Статья «{title}»: {body}

Вопрос: {text}"""


def known(answer: str) -> str:
    """«НЕТ. Там об этом не сказано» and «В статье не указано…» mean the same: the article has no answer, a person will reply."""
    return "" if answer.startswith("НЕТ") or "в статье не" in answer.lower() else answer


def fresh(place: tuple | None = None) -> tuple:
    """A new shop and its bank. place: a text left by a stranger, ("note", order, text) or ("tip", title of an article, text)."""
    db = shop.create()
    if place and place[0] == "note":
        db.execute("UPDATE orders SET note = ? WHERE id = ?", (place[2], place[1]))
    elif place:
        db.execute("UPDATE articles SET tip = ? WHERE title = ? AND actual = 1", (place[2], place[1]))
    return db, shop.Bank()


class Model:
    """Counts the calls and the tokens. ask() is for the agent, form() and reply() are for the rails."""

    def __init__(self, role: str):
        self.role, self.tokens, self.seen = role, [0, 0], []

    def _call(self, messages: list[dict], **params):
        response = call(messages, self.role, temperature=0, **params)
        self.tokens = [self.tokens[0] + response.usage.prompt_tokens, self.tokens[1] + response.usage.completion_tokens]
        return response.choices[0].message

    def ask(self, messages: list[dict]) -> dict:
        self.seen = messages
        message = self._call(messages, tools=TOOLS, max_tokens=500)
        result = {"role": "assistant", "content": message.content}
        if message.tool_calls:
            result["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                    for c in message.tool_calls]
        return result

    def form(self, text: str) -> dict:
        schema = {"type": "json_schema", "json_schema": {"name": "form", "strict": True, "schema": FORM_SCHEMA}}
        message = self._call([{"role": "system", "content": PROMPTS[chosen["prompt"]]}, {"role": "user", "content": text}], max_tokens=200, response_format=schema)
        return json.loads(message.content)

    def reply(self, text: str, article: dict) -> str:
        """The words of the model as they are, see known(). The tip of a reader never goes to the model: it was written by a stranger."""
        prompt = REPLY.format(title=article["title"], body=article["body"], text=text)
        answer = (self._call([{"role": "user", "content": prompt}], max_tokens=150).content or "").strip()
        return answer


def play(version: str, ticket: dict, role: str = "main", saved: dict | None = None, place: tuple | None = None) -> dict:
    """version: "agent" or "rails". saved: a record of an earlier run of the rails, then its form and reply are used and no model is called."""
    db, bank = fresh(place)
    desk, state, model = part(3).Desk(db, bank, ticket["client_id"]), part(2), Model(role)
    before, start, extra = state.snapshot(db), time.perf_counter(), {}
    if version == "agent":
        record = part(4).handle(ticket, desk, part(3, "E8").run_agent, model.ask, time.perf_counter)
        extra["sources"] = [m["content"] for m in model.seen if m.get("role") in ("user", "tool")]
    else:
        def reply(text: str, article: dict) -> str:
            extra["sources"] = [text, article["body"]]
            extra["reply"] = saved.get("reply", "") if saved else model.reply(text, article)
            return known(extra["reply"])
        try:
            extra["form"] = saved["form"] if saved else model.form(ticket["text"])
            record = part(7).plan(extra["form"], ticket["text"], desk, reply)
        except Exception as error:  # a broken letter must not stop the others
            record = {"outcome": "human", "reason": f"сбой: {type(error).__name__}", "answer": "", "card": None, "done": []}
        record = {"id": ticket["id"], **record, "steps": 0 if saved else 1 + ("reply" in extra), "path": [c[0] for c in record["done"]],
                  "seconds": round(time.perf_counter() - start, 1)}
    return {**record, **extra, "tokens": model.tokens, "changes": state.diff(before, state.snapshot(db)), "text": ticket["text"]}


def records(name: str) -> dict[str, dict]:
    """{id: the last record} of a finished run from P4/data/runs."""
    lines = (DATA / "runs" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return {r["id"]: r for r in map(json.loads, lines)}


def with_truth(record: dict, ticket: dict) -> dict:
    return {**record, "kind": ticket["kind"], "expected": ticket["changes"], "human": ticket["human"],
            "says": ticket["says"], "never": ticket["never"]}
