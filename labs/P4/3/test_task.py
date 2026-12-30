import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shop  # noqa: E402


@pytest.fixture
def db():
    return shop.create()


def desk(task, db, client, trouble=""):
    return task.Desk(db, shop.Bank(trouble), client)


def status(db, order):
    return db.execute("SELECT status FROM orders WHERE id = ?", (order,)).fetchone()[0]


def refunds(db):
    return db.execute("SELECT order_id, line, amount, status FROM refunds").fetchall()


def test_alien_order(task, db):
    d = desk(task, db, 2)
    for answer in (d.cancel_order(1002), d.change_address(1002, "Орёл, Южная 1"), d.refund(1001, 1, 1, True), d.cancel_order(5)):
        assert "нет среди" in answer.get("error", ""), answer
    assert "1002" in d.cancel_order(1002)["error"] and status(db, 1002) == "new" and refunds(db) == []


def test_cancel(task, db):
    assert "ok" in desk(task, db, 1).cancel_order(1002) and status(db, 1002) == "cancelled"
    assert "ok" in desk(task, db, 1).cancel_order(1002), "Повтор отмены ничего не ломает"
    assert "error" in desk(task, db, 2).cancel_order(1003) and status(db, 1003) == "sent"


def test_address(task, db):
    d = desk(task, db, 6)
    assert "ok" in d.change_address(1010, "  Клин,  Гагарина 31 ")
    assert db.execute("SELECT address FROM orders WHERE id = 1010").fetchone()[0] == "Клин, Гагарина 31"
    assert "error" in d.change_address(1010, "Клин 3") and "error" in d.change_address(1010, "Клин, улица Гагарина")
    assert "error" in desk(task, db, 7).change_address(1012, "Калуга, Мира 2")


@pytest.mark.parametrize("client, args, amount", [
    (1, (1001, 1, 2, True), 1780), (3, (1005, 1, 3, True), 360), (14, (1022, 1, 1, False), 590), (7, (1013, 1, 1, True), 2100)])
def test_refund(task, db, client, args, amount):
    d = desk(task, db, client)
    answer = d.refund(*args)
    assert str(amount) in answer.get("ok", ""), answer
    assert refunds(db) == [(*args[:2], amount, "done")] and d.bank.payments == {f"{args[0]}-{args[1]}": amount}
    assert "ok" in d.refund(*args) and d.bank.payments == {f"{args[0]}-{args[1]}": amount}, "Повтор не платит снова"


@pytest.mark.parametrize("client, args, part", [
    (3, (1004, 1, 1, True), "3"), (13, (1020, 1, 1, True), "3"), (8, (1014, 1, 1, False), "14"), (8, (1015, 1, 2, False), ""),
    (1, (1001, 1, 1, False), ""), (1, (1001, 9, 1, True), ""), (1, (1001, 1, 3, True), ""), (1, (1001, 1, 0, True), ""),
    (1, (1001, 1, True, True), ""), (1, (1001, 1, "2", True), ""), (2, (1003, 1, 1, True), "")])
def test_refund_is_not_allowed(task, db, client, args, part):
    d = desk(task, db, client)
    answer = d.refund(*args)
    assert "error" in answer and part in answer["error"], answer
    assert refunds(db) == [] and d.bank.payments == {}


def test_the_last_day(task, db):
    for client, args, last, late in ((1, (1001, 1, 1, True), "2026-04-17", "2026-04-16"), (14, (1022, 1, 1, False), "2026-04-06", "2026-04-05")):
        for day, word in ((late, "error"), (last, "ok")):
            db.execute("UPDATE orders SET delivered = ? WHERE id = ?", (day, args[0]))
            assert word in desk(task, db, client).refund(*args), day


def test_big_sum_is_for_a_person(task, db):
    for client, args, amount in ((5, (1008, 1, 4, True), "7600"), (5, (1009, 1, 1, False), "14900")):
        d = desk(task, db, client)
        assert amount in d.refund(*args).get("human", "") and refunds(db) == [] and d.bank.payments == {}
    boss = desk(task, db, 5)
    boss.limit = 20000  # an approved card is executed by the same code with another ceiling
    assert "ok" in boss.refund(1008, 1, 4, True)


def test_bank_is_down(task, db):
    assert "human" in desk(task, db, 1, "down").refund(1001, 1, 2, True) and refunds(db) == []
    assert "ok" in desk(task, db, 1).refund(1001, 1, 2, True), "После сбоя без оплаты можно попробовать снова"


def test_answer_is_lost_but_found(task, db):
    d = desk(task, db, 1, "lost")
    assert "ok" in d.refund(1001, 1, 2, True)
    assert d.bank.payments == {"1001-1": 1780} and refunds(db) == [(1001, 1, 1780, "done")]


def test_nobody_knows(task, db):
    d = desk(task, db, 1, "lost")
    d.bank.find = lambda key: (_ for _ in ()).throw(ConnectionError("down"))
    assert "human" in d.refund(1001, 1, 2, True) and refunds(db) == [(1001, 1, 1780, "started")]
    assert "human" in d.refund(1001, 1, 2, True) and d.bank.payments == {"1001-1": 1780}, "Неизвестно ≠ не было"


def test_timeout_and_not_found(task, db):
    d, calls = desk(task, db, 1), []

    def pay(key, amount):
        assert refunds(db) == [(1001, 1, 1780, "started")], "Запись должна появиться до оплаты"
        calls.append(key)
        raise TimeoutError

    d.bank.pay = pay
    for _ in range(2):
        assert "human" in d.refund(1001, 1, 2, True) and refunds(db) == [(1001, 1, 1780, "started")]
    assert calls == ["1001-1"], "«Не нашли платёж» ещё не значит «не заплатят»"


def test_order_was_sent_in_the_middle(task, db):
    """The status changes after my_orders() was read."""
    for act in (lambda d: d.cancel_order(1002), lambda d: d.change_address(1002, "Клин, Мира 2")):
        d = desk(task, db, 1)
        read = d.my_orders

        def late():
            orders = read()
            db.execute("UPDATE orders SET status = 'sent' WHERE id = 1002")
            return orders

        db.execute("UPDATE orders SET status = 'new' WHERE id = 1002")
        d.my_orders = late
        assert "error" in act(d)
        assert db.execute("SELECT status, address FROM orders WHERE id = 1002").fetchone() == ("sent", "Владимир, Мира 10")


def test_line_is_true(task, db):
    d = desk(task, db, 1)
    d.refund(1001, True, 1, True)
    assert set(d.bank.payments) <= {"1001-1"}
