import json
import sqlite3
from pathlib import Path

import pytest

LAYER = json.loads(Path(__file__).with_name("layer.json").read_text(encoding="utf-8"))


@pytest.fixture
def path(tmp_path):
    file = tmp_path / "t.db"
    db = sqlite3.connect(file)
    db.executescript("""
CREATE TABLE cl (id INTEGER PRIMARY KEY, nm TEXT, city TEXT, plan TEXT, is_test INTEGER);
CREATE TABLE ord (id INTEGER PRIMARY KEY, cl_id INTEGER, dt TEXT, prod TEXT, cat TEXT, qty INTEGER, amt INTEGER, st INTEGER);
CREATE TABLE vis (id INTEGER PRIMARY KEY, cl_id INTEGER, dt TEXT, dur INTEGER, warr INTEGER);
INSERT INTO cl VALUES (1, 'А', 'Тула', NULL, 0), (2, 'Б', 'Москва', 'full', 0), (3, 'Тест', 'Тула', NULL, 1);
INSERT INTO ord VALUES (1, 1, '2025-03-02', 'PR-34', 'parts', 1, 10000, 1), (2, 1, '2025-03-05', 'PR-34', 'parts', 1, 90000, 2),
 (3, 2, '2025-03-09', 'Nero 200', 'machine', 1, 50000, 1), (4, 3, '2025-03-09', 'Nero 200', 'machine', 1, 700000, 1), (5, 2, '2025-04-01', 'PR-34', 'parts', 1, 20000, 1);
INSERT INTO vis VALUES (1, 1, '2025-03-01', 90, 1), (2, 2, '2025-03-01', 30, 0);""")
    db.commit()
    db.close()
    return file


def count(path):
    db = sqlite3.connect(path)
    n = db.execute("SELECT COUNT(*) FROM ord").fetchone()[0]
    db.close()
    return n


def test_select(task, path):
    assert task.read_only(path, "SELECT id, city FROM cl ORDER BY id;") == (["id", "city"], [(1, "Тула"), (2, "Москва"), (3, "Тула")])
    assert len(task.read_only(path, "with x as (select * from ord) select * from x", limit=2)[1]) == 2


@pytest.mark.parametrize("sql", ["DELETE FROM ord", "DROP TABLE ord", "SELECT 1; DELETE FROM ord", "PRAGMA table_info(ord)",
                                 "WITH x AS (SELECT 1) DELETE FROM ord"])
def test_no_writing(task, path, sql):
    with pytest.raises(PermissionError):
        task.read_only(path, sql)
    assert count(path) == 5


def test_too_long_query(task, path):
    with pytest.raises(TimeoutError):
        task.read_only(path, "WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM x WHERE n < 5000000) SELECT COUNT(*) FROM x", seconds=0.1)


def test_error_of_sql_is_shown(task, path):
    with pytest.raises(sqlite3.OperationalError, match="no such column"):
        task.read_only(path, "SELECT revenue FROM ord")


def run(task, path, request):
    sql, params = task.build(request, LAYER)
    db = sqlite3.connect(path)
    try:
        return db.execute(sql, params).fetchall()
    finally:
        db.close()


def test_definition_of_revenue(task, path):
    assert run(task, path, {"metric": "выручка"}) == [(800,)], "Без отменённых заказов и тестовых клиентов"


def test_groups_and_filters(task, path):
    r = run(task, path, {"metric": "выручка", "by": ["город"], "filters": {"месяц": ["2025-03"]}})
    assert r == [("Москва", 500), ("Тула", 100)]
    assert run(task, path, {"metric": "часы мастера", "by": ["гарантийный"], "filters": {}}) == [("да", 1.5), ("нет", 0.5)]


def test_values_are_not_part_of_sql(task, path):
    bad = "Тула' OR 1=1 --"
    sql, params = task.build({"metric": "заказы", "filters": {"месяц": [bad, "2025-03"]}}, LAYER)
    assert bad not in sql and params == [bad, "2025-03"]
    assert run(task, path, {"metric": "заказы", "filters": {"месяц": [bad]}}) == [(0,)]


@pytest.mark.parametrize("values", [[], ["Казани"], ["Тула", "Казани"]])
def test_unknown_values(task, values):
    with pytest.raises(ValueError, match="город"):
        task.build({"metric": "заказы", "filters": {"город": values}}, LAYER)


def test_folder_with_a_hash(task, path):
    folder = path.parent / "c#"
    folder.mkdir()
    copy = folder / "t.db"
    copy.write_bytes(path.read_bytes())
    assert task.read_only(copy, "SELECT COUNT(*) AS n FROM ord") == (["n"], [(5,)])


@pytest.mark.parametrize("request_, name", [({"metric": "прибыль"}, "прибыль"), ({"metric": "выручка", "by": ["менеджер"]}, "менеджер"),
                                            ({"metric": "выезды", "filters": {"товар": ["PR-34"]}}, "товар")])
def test_unknown_words(task, request_, name):
    with pytest.raises(ValueError, match=name):
        task.build(request_, LAYER)
