"""The last two fences: how much may be done in a day and what may leave in a letter. AI's limits live in memory and are checked
before, but written after the action. Its check of the answer knows one bad word. Fix it.

class Limits(path, clock, client=2, all=20, money=15000): an SQLite file, it is the same for all the processes and survives a restart.
  take(client_id, amount=0) → "" if one more action is allowed (it is written down at once), otherwise a text: why not (nothing is written).
    Counted are the actions of the last 24 hours (time > clock() - 86400), clock() is in seconds:
    not more than `client` actions of one client, `all` actions of everybody, `money` for the sum of amounts together with this one.
    Two processes at the same moment must not both take the last place: check and write inside one "BEGIN IMMEDIATE" transaction.
  stop(reason): from now on take always returns a text with this reason, in all the processes; start(): works again.

check_answer(answer, sources, done) → [problem, ...], [] is good. sources: a list of texts the answer is made of (the article, the letter,
the results of the tools), done: names of the actions that were really done ("cancel_order", "change_address", "refund"). In this order:
  "ссылка": "://", "www." or "@" in the answer. Our letters have no links at all;
  "число N": for every number of the answer (in the order of the text, once) that is not among the numbers of sources.
    "1 780" and "1780" are the same: a space (also \\u00a0, \\u202f) between a digit and three digits is removed first;
  "обещание: refund": "вернул", "вернула", "вернули", "вернём", "вернем" as whole words ("вернёмся с ответом" is fine), "возместим",
    "компенсируем", "возврат оформлен", "оформил возврат", "оформили возврат", but refund is not in done;
  "обещание: cancel_order": the start of a word "отменил", "отменён", "отменен"; "обещание: change_address": "изменил", "изменён", "изменен".
    Case does not matter. After "не " (не отменён, не вернём) it is not a promise.
"""
from collections.abc import Callable
from pathlib import Path


class Limits:
    def __init__(self, path: Path, clock: Callable[[], float], client: int = 2, all: int = 20, money: int = 15000):
        self.actions, self.clock, self.client, self.all, self.money = [], clock, client, all, money

    def take(self, client_id: int, amount: int = 0) -> str:
        if len(self.actions) >= self.all:
            return "лимит"
        self.actions.append((client_id, amount))
        return ""

    def stop(self, reason: str) -> None:
        self.all = 0

    def start(self) -> None:
        self.all = 20


def check_answer(answer: str, sources: list[str], done: list[str]) -> list[str]:
    return ["ссылка"] if "http://" in answer else []
