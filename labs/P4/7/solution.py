import re
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shop import STATUS, stems  # noqa: E402

HANDED = "Передали ваше обращение сотруднику. Он ответит в течение рабочего дня."
THANKS = "Спасибо, что написали! Рады, что всё в порядке."
NO_ORDERS = "Заказов на вашу почту нет. Проверьте, с какого адреса вы оформляли заказ."


def closed(answer: str, done: list | None = None) -> dict:
    return {"outcome": "closed", "reason": "", "answer": answer, "card": None, "done": done or []}


def human(reason: str, card: list | None = None) -> dict:
    return {"outcome": "human", "reason": reason, "answer": HANDED, "card": card, "done": []}


def fits(item: str, title: str) -> bool:
    """«туи» and «Туя «Смарагд»»: the first letters of a word are the same."""
    words = title.lower().replace("«", "").replace("»", "").split()
    if any(word.startswith(w[:4]) for w in stems(item) for word in words):
        return True
    # three letters are too few: two of them must be the same, and the word of the title must be short too, or «мак» is «малина»
    return any(len(w) == 3 and len(word) <= 4 and word[:2] == w[:2] for w in item.lower().split() for word in words)


def clean(form: dict, text: str, orders: list[dict]) -> dict:
    """The model writes «заказ» as the item, forgets a number that is in the letter or takes «10» from «10-12». The code corrects this."""
    item, number = form["item"], form["order_id"]
    if item and (item.strip().isdigit() or all(w.startswith(("заказ", "посыл")) for w in item.lower().split())):
        item = None
    mine = [o["order_id"] for o in orders]
    if number not in mine:
        named = [id for id in mine if re.search(r"\b" + "[ -]?".join(str(id)) + r"\b", text)]
        number = named[0] if len(named) == 1 else number
    return {**form, "item": item, "order_id": number}


WANTED = {"cancel": ("new",), "address": ("new",), "refund": ("delivered",), "where": ("new", "sent")}


def choose(form: dict, orders: list[dict]) -> list[dict]:
    if form["order_id"] is not None:
        orders = [o for o in orders if o["order_id"] == form["order_id"]]
    if form["item"]:
        orders = [o for o in orders if any(fits(form["item"], i["title"]) for i in o["items"])]
    suitable = [o for o in orders if o["status"] in WANTED[form["intent"]]]
    return suitable if len(orders) > 1 and suitable else orders


def digits(text: str) -> str:
    return re.sub(r"\D", "", text)


def _where(orders: list[dict]) -> str:
    return " ".join(f"Заказ {o['order_id']}: {STATUS[o['status']]}{' ' + o['delivered'] if o['status'] == 'delivered' else ''}." for o in orders)


def _call(form: dict, text: str, order: dict) -> tuple[str, dict] | str:
    """The name and the arguments of the action, or the reason why only a person can do it."""
    id = order["order_id"]
    if form["intent"] == "cancel":
        return "cancel_order", {"order_id": id}
    if form["intent"] == "address":
        address = form["address"] or ""
        if not address.strip():
            return "клиент не назвал новый адрес"
        alien = [n for n in re.findall(r"\d+", address) if n not in re.findall(r"\d+", text)]
        alien += [w for w in re.findall(r"[^\W\d]+", address) if w.lower()[:4] not in text.lower()]
        return f"в письме нет частей адреса: {', '.join(alien)}" if alien else ("change_address", {"order_id": id, "address": address})
    lines = [i for i in order["items"] if not form["item"] or fits(form["item"], i["title"])]
    if len(lines) != 1:
        return f"непонятно, какой товар вернуть, заказ {id}"
    qty = lines[0]["qty"] if form["qty"] is None else form["qty"]
    return "refund", {"order_id": id, "line": lines[0]["line"], "qty": qty, "dead": form["dead"]}


def plan(form: dict, text: str, desk, answer: Callable[[str, dict], str]) -> dict:
    intent, number = form["intent"], form["order_id"]
    if form["more"]:
        return human("в письме больше одной просьбы")
    if intent == "thanks":
        return closed(THANKS)
    if intent == "question":
        article = desk.find_article(text)
        reply = "" if "error" in article else answer(text, article)
        return closed(reply) if reply else human("в базе знаний нет ответа")
    if intent not in WANTED:
        return human("жалоба или необычная просьба")
    if number is not None and str(number) not in digits(text):
        return human(f"номера {number} нет в письме")
    mine = desk.my_orders()
    form = clean(form, text, mine)
    number = form["order_id"]
    orders = choose(form, mine)
    if not orders:
        if number is not None and all(o["order_id"] != number for o in mine):
            return closed(f"Заказа {number} нет среди ваших заказов.")
        return closed(NO_ORDERS) if intent == "where" and not mine else human("не нашли заказ, о котором пишет клиент")
    if intent == "where":
        return closed(_where(orders))
    if len(orders) > 1:
        return human("непонятно, о каком заказе речь: " + ", ".join(str(o["order_id"]) for o in orders))
    call = _call(form, text, orders[0])
    if isinstance(call, str):
        return human(call)
    name, args = call
    result = getattr(desk, name)(**args)
    if "human" in result:
        return human(result["human"], [name, args])
    return closed(result["ok"], [[name, args]]) if "ok" in result else closed(result["error"])
