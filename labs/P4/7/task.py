"""The rails: the model only fills a form, the code decides what to do. AI's version takes the first order when it is not clear which
one, believes a number that is not in the letter and does half of a double request. Fix it.

The form (made by the model): {"intent": "where" | "cancel" | "address" | "refund" | "question" | "thanks" | "other", "order_id": int or None,
"item": str or None, "qty": int or None, "dead": bool, "address": str or None, "more": bool — there is one more request in the letter}.

choose(form, orders) → the orders that may be meant (orders is the result of my_orders):
  1. order_id is given: only the order with this number;
  2. item is given: only the orders with a suitable thing, see fits();
  3. more than one is left: if some of them have a suitable status, only these. cancel, address: "new"; refund: "delivered"; where: "new", "sent".

plan(form, text, desk, answer) → {"outcome", "reason", "answer", "card", "done"}: closed(...) or human(...) below. text is the letter,
desk is your Desk of P4.3, answer(text, article) asks the model and returns a text or "". In this order:
  - "more", intent "other" or unknown → human;
  - "thanks" → closed with THANKS;
  - "question": desk.find_article(text) returned {"error"} → human; the answer is empty → human; otherwise closed with the answer;
  - order_id is given, but its digits do not stand together in the digits of the letter ("№10-12" → 1012) → human;
  - the form is corrected by the letter: clean(form, text, orders) is ready, use its item and order_id below;
  - no suitable orders: order_id is given and it is not among the client's orders → closed with "Заказа N нет среди ваших заказов.";
    intent "where" and the client has no orders → closed with NO_ORDERS; otherwise → human;
  - "where" → closed: for every chosen order a line "Заказ N: STATUS." (words from STATUS of shop.py, for delivered also the date), joined by spaces;
  - cancel, address, refund with more than one order → human;
  - "address": no address → human; a number or a word (its first 4 letters) of the address is not in the letter → human; otherwise desk.change_address;
  - "refund": the lines of the order that fit the item (no item: all the lines). Not exactly one → human. qty None: the whole line.
    desk.refund(order_id, line, qty, dead);
  - the result of the desk: {"ok"} → closed, done = [[name, args]]; {"error"} → closed with its text: this is a polite refusal;
    {"human"} → human with its text and card = [name, args].
Every human() has a reason that is not empty.
"""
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


def choose(form: dict, orders: list[dict]) -> list[dict]:
    return [o for o in orders if o["order_id"] == form["order_id"]] or orders[:1]


def plan(form: dict, text: str, desk, answer: Callable[[str, dict], str]) -> dict:
    if form["intent"] == "thanks":
        return closed(THANKS)
    if form["intent"] == "question":
        return closed(answer(text, desk.find_article(text)))
    if form["intent"] not in ("where", "cancel", "address", "refund"):
        return human("другое")
    order = choose(form, desk.my_orders())[0]
    id = order["order_id"]
    if form["intent"] == "where":
        return closed(f"Заказ {id}: {STATUS[order['status']]}.")
    if form["intent"] == "cancel":
        result = desk.cancel_order(order_id=id)
    elif form["intent"] == "address":
        result = desk.change_address(order_id=id, address=form["address"] or "")
    else:
        result = desk.refund(order_id=id, line=1, qty=form["qty"] or 1, dead=form["dead"])
    return closed(result.get("ok") or result.get("error") or "Готово.")
