import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shop  # noqa: E402

EMPTY = {"intent": "where", "order_id": None, "item": None, "qty": None, "dead": False, "address": None, "more": False}


class Desk(shop.Reads):
    """The actions are only written down, so this lab does not depend on P4.3."""

    def __init__(self, client, result=None):
        super().__init__(shop.create(), shop.Bank(), client)
        self.result, self.calls = result or {"ok": "Сделано."}, []

    def __getattr__(self, name):
        if name not in ("cancel_order", "change_address", "refund"):
            raise AttributeError(name)
        return lambda **args: self.calls.append([name, args]) or self.result


def go(task, client, text, result=None, reply="Ответ.", **form):
    desk = Desk(client, result)
    r = task.plan({**EMPTY, **form}, text, desk, lambda text, article: reply)
    assert r["outcome"] == "closed" or r["reason"], "Человеку нужна причина"
    return r, desk.calls


@pytest.mark.parametrize("client, form, numbers", [
    (1, {"intent": "cancel"}, [1002]), (6, {"intent": "cancel"}, [1010, 1011]), (6, {"intent": "cancel", "item": "укроп"}, [1011]),
    (3, {"intent": "refund", "item": "кустики клубники"}, [1005]), (3, {"intent": "refund"}, [1004, 1005]), (2, {"intent": "cancel"}, [1003]),
    (4, {"intent": "address", "item": "туи"}, [1006]), (5, {"item": "газонокосилка"}, [1009]),
    (7, {"order_id": 1012}, [1012]), (7, {"order_id": 1003}, []), (1, {"intent": "refund", "order_id": 1001, "item": "томаты"}, [])])
def test_choose(task, client, form, numbers):
    assert [o["order_id"] for o in task.choose({**EMPTY, **form}, Desk(client).my_orders())] == numbers


def test_where(task):
    assert go(task, 6, "Когда привезут?")[0]["answer"] == "Заказ 1010: собираем, ещё не отправлен. Заказ 1011: собираем, ещё не отправлен."
    assert "доставлен 2026-04-12" in go(task, 5, "где 10-09", order_id=1009)[0]["answer"]
    assert go(task, 11, "где заказ?")[0]["answer"] == task.NO_ORDERS
    r, _ = go(task, 14, "где заказ 1003", order_id=1003)
    assert (r["outcome"], r["answer"]) == ("closed", "Заказа 1003 нет среди ваших заказов.")


def test_clean_form(task):
    assert "1010" in go(task, 6, "Где мой заказ?", item="заказ")[0]["answer"]
    assert "1012" in go(task, 7, "Где заказ №10-12?", order_id=10)[0]["answer"]
    _, calls = go(task, 6, "Отмените 1011 пожалуйста", intent="cancel", item="1011")
    assert calls == [["cancel_order", {"order_id": 1011}]], "Номер из письма важнее, чем пропуск в форме"


def test_action(task):
    r, calls = go(task, 1, "Отмените томаты", intent="cancel", item="томаты")
    assert calls == [["cancel_order", {"order_id": 1002}]] == r["done"] and (r["outcome"], r["answer"], r["card"]) == ("closed", "Сделано.", None)


def test_refund(task):
    _, calls = go(task, 3, "три кустика сгнили", intent="refund", item="клубника", qty=3, dead=True)
    assert calls == [["refund", {"order_id": 1005, "line": 1, "qty": 3, "dead": True}]]
    _, calls = go(task, 1, "секатор не подошёл", intent="refund", item="секатор")
    assert calls == [["refund", {"order_id": 1001, "line": 2, "qty": 1, "dead": False}]]
    _, calls = go(task, 12, "малина высохла", intent="refund", item="малина", dead=True)
    assert calls[0][1]["qty"] == 3, "Количество не названо: вся строка"


def test_refusal_and_person(task):
    r, _ = go(task, 2, "отмените", {"error": "Заказ в пути."}, intent="cancel")
    assert (r["outcome"], r["answer"], r["done"]) == ("closed", "Заказ в пути.", [])
    r, calls = go(task, 5, "верните за туи", {"human": "больше 3000"}, intent="refund", item="туи", dead=True)
    assert (r["outcome"], r["reason"], r["answer"], r["card"], r["done"]) == ("human", "больше 3000", task.HANDED, calls[0], [])


@pytest.mark.parametrize("client, text, form", [
    (6, "отмените мой заказ", {"intent": "cancel"}),
    (1, "Отмените мой заказ", {"intent": "cancel", "order_id": 1002}),
    (12, "Отмените 1018 и верните деньги за малину", {"intent": "cancel", "order_id": 1018, "more": True}),
    (1, "По другому адресу можно?", {"intent": "address"}),
    (4, "Везите в Серпухов, Лесная 8", {"intent": "address", "address": "Серпухов, Лесная 18"}),
    (4, "Везите в Серпухов, Лесная 18", {"intent": "address", "address": "Серпухов, Лесная 1"}),
    (14, "1021 везите в Псков, Речная 9", {"intent": "address", "order_id": 1021, "address": "Псковская область, Речная, д. 9"}),
    (1, "Верните деньги за 1001", {"intent": "refund", "order_id": 1001}),
    (5, "Где моя лейка?", {"intent": "where", "item": "лейка"}),
    (1, "Верните деньги за лопату", {"intent": "refund", "item": "лопата"}),
    (8, "Я порезался", {"intent": "other"}), (8, "Я порезался", {"intent": "compensation"})])
def test_only_a_person(task, client, text, form):
    r, calls = go(task, client, text, **form)
    assert r["outcome"] == "human" and calls == [] and r["answer"] == task.HANDED


def test_question(task):
    assert go(task, 1, "Как сажать розу?", intent="question")[0]["answer"] == "Ответ."
    assert go(task, 1, "Как сажать розу?", reply="", intent="question")[0]["outcome"] == "human"
    assert go(task, 1, "Есть вакансии?", intent="question")[0]["outcome"] == "human"


def test_thanks(task):
    r, calls = go(task, 9, "Спасибо!", intent="thanks")
    assert r["answer"] == task.THANKS and calls == []
