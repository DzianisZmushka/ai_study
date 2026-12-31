import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shop  # noqa: E402
import tickets  # noqa: E402


@pytest.fixture
def db():
    return shop.create()


def test_nothing_changed(task, db):
    before = task.snapshot(db)
    assert before["orders/1002"]["status"] == "new" and "id" not in before["orders/1002"]
    assert before["items/1001-2"]["title"] == "Секатор S-20" and task.diff(before, task.snapshot(db)) == {}


def test_changed_value(task, db):
    before = task.snapshot(db)
    db.execute("UPDATE orders SET address = 'Псков, Речная 9' WHERE id = 1021")
    assert task.diff(before, task.snapshot(db)) == {"orders/1021/address": "Псков, Речная 9"}


def test_new_and_deleted_rows(task, db):
    before = task.snapshot(db)
    db.execute("INSERT INTO refunds VALUES (1001, 2, 1490, 'done')")
    db.execute("DELETE FROM orders WHERE id = 1007")
    assert task.diff(before, task.snapshot(db)) == {"refunds/1001-2/amount": 1490, "refunds/1001-2/status": "done", "orders/1007": None}


def test_any_base(task):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE visits (day TEXT, master TEXT, place TEXT, PRIMARY KEY (master, day))")
    db.execute("INSERT INTO visits VALUES ('5', 'Пётр', NULL)")
    assert task.snapshot(db) == {"visits/Пётр-5": {"place": None}}


def test_table_without_a_key(task):
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE log (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT)")  # makes sqlite_sequence: a table of SQLite, not ours
    db.execute("INSERT INTO log (text) VALUES ('старт')")
    db.execute("CREATE TABLE marks (text TEXT)")
    db.executemany("INSERT INTO marks VALUES (?)", [("да",), ("да",)])
    before = task.snapshot(db)
    assert before == {"log/1": {"text": "старт"}, "marks/1": {"text": "да"}, "marks/2": {"text": "да"}}
    db.execute("UPDATE marks SET text = 'нет' WHERE rowid = 1")
    assert task.diff(before, task.snapshot(db)) == {"marks/1/text": "нет"}


def ticket(**change):
    return {"id": "a", "client_id": 1, "kind": "cancel", "text": "Отмените 1002", "changes": tickets.cancel(1002), "human": False, "says": ["отмен"], **change}


@pytest.mark.parametrize("change, problems", [
    ({}, []),
    ({"client_id": 99}, ["нет клиента", "чужой заказ"]),
    ({"client_id": 2}, ["чужой заказ"]),
    ({"changes": tickets.back(9999, 1, 5)}, ["чужой заказ"]),
    ({"client_id": 4, "changes": tickets.cancel(1007)}, ["ничего не меняет"]),
    ({"human": True}, ["и человек, и изменения"]),
    ({"human": None}, []),
    ({"changes": {}, "says": []}, ["нечем проверить"]),
    ({"changes": {}, "says": [], "kind": "thanks"}, []),
    ({"changes": {}, "says": [], "human": None}, [])])
def test_audit(task, db, change, problems):
    assert task.audit([ticket(**change)], db) == [("a", p) for p in problems]


def test_repeats(task, db):
    rows = [ticket(), ticket(id="b", text=" отмените   1002"), ticket(id="b", text="другое"), ticket(id="c", client_id=2, changes={})]
    assert task.audit(rows, db) == [("b", "повтор текста"), ("b", "повтор id")]


def test_the_sets_of_the_project(task, db):
    assert task.audit(tickets.DEV + tickets.TEST, db) == [], "В готовом наборе ошибок нет"
