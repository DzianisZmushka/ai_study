import sqlite3

import pytest

NAMES = [("D4", "bolt_long", 10), ("C3", "Washer 200", 12), ("B2", "O'Ring 20%", 0), ("A1", "Bolt 10mm", 5)]


class SlowClient(sqlite3.Connection):
    """Between the first statement and the second one another process tries to take three pieces."""
    rival, statements = None, 0

    def execute(self, *args):
        self.statements += 1
        if self.rival and self.statements == 2:
            self.rival()
        return super().execute(*args)


@pytest.fixture
def path(tmp_path):
    file = tmp_path / "stock.db"
    db = sqlite3.connect(file)
    db.executescript("CREATE TABLE stock(sku, name, free); CREATE TABLE reservations(order_id, sku, qty);"
                     "CREATE TABLE batches(id, sku, good_until);")
    db.executemany("INSERT INTO stock VALUES (?, ?, ?)", NAMES)
    db.executemany("INSERT INTO batches VALUES (?, 'A1', ?)",
                   [(1, "2026-05-09"), (4, "2026-04-30"), (2, "2026-04-30"), (3, "2026-05-10"), (5, "2026-05-08")])
    db.commit()
    db.close()
    return file


@pytest.fixture
def db(path):
    connection = sqlite3.connect(path)
    yield connection
    connection.close()


def state(path):
    db = sqlite3.connect(path)
    free = db.execute("SELECT free FROM stock WHERE sku = 'A1'").fetchone()[0]
    taken = db.execute("SELECT coalesce(sum(qty), 0) FROM reservations").fetchone()[0]
    db.close()
    return free, taken


def test_reserve(task, db, path):
    assert task.reserve(db, "A1", 7, 5) is True, "Последняя штука на складе тоже продаётся"
    assert state(path) == (0, 5)
    assert task.reserve(db, "A1", 8, 1) is False
    assert state(path) == (0, 5), "Отказ не должен менять данные"


def test_reserve_bad_input(task, db, path):
    with pytest.raises(KeyError):
        task.reserve(db, "Z9", 1, 1)
    for qty in (0, -3):
        with pytest.raises(ValueError):
            task.reserve(db, "A1", 1, qty)
    assert state(path) == (5, 0)


def test_two_processes(task, path):
    db = sqlite3.connect(path, factory=SlowClient)

    def rival():
        other = sqlite3.connect(path, timeout=0)
        try:
            if other.execute("UPDATE stock SET free = free - 3 WHERE sku = 'A1' AND free >= 3").rowcount:
                other.execute("INSERT INTO reservations VALUES (99, 'A1', 3)")
                other.commit()
        except sqlite3.OperationalError:
            pass  # the table is locked, the rival will come later
        finally:
            other.close()

    db.rival = rival
    task.reserve(db, "A1", 1, 4)
    db.close()
    free, taken = state(path)
    assert free >= 0 and free + taken == 5, f"Было 5 штук, теперь свободно {free}, а продано {taken}"


def test_find(task, db):
    assert task.find(db, "olt") == ["Bolt 10mm", "bolt_long"]
    assert task.find(db, "Bolt") == ["Bolt 10mm"], "Регистр букв важен"


def test_find_text_from_user(task, db):
    assert task.find(db, "O'Ring") == ["O'Ring 20%"], "Кавычка — обычный символ"
    assert task.find(db, "20%") == ["O'Ring 20%"], "Процент — обычный символ"
    assert task.find(db, "' OR 1=1 --") == [], "Текст пользователя выполнился как часть запроса"


def test_expired(task, db):
    assert task.expired(db, "2026-05-09") == [2, 4, 5], "Сначала самые старые, партия с датой «сегодня» ещё годна"


def test_low_stock(task, db):
    assert task.low_stock(db) == ["A1", "B2", "D4"]
    assert task.low_stock(db, 0) == ["B2"], "Ноль — обычный предел"


def test_broken_database(task):
    empty = sqlite3.connect(":memory:")
    for call in (lambda: task.expired(empty, "2026-05-09"), lambda: task.low_stock(empty), lambda: task.find(empty, "a")):
        with pytest.raises(sqlite3.Error):
            call()
