import sqlite3
import time

import pytest

VIEWS = """
CREATE VIEW v_visits AS SELECT id AS visit_id, 'Невский' AS branch, 100 * id AS revenue FROM pat;
CREATE VIEW v_plan AS SELECT 'Невский' AS branch, 5 AS plan;"""


def names(file):
    db = sqlite3.connect(file)
    found = {name for (name,) in db.execute("SELECT name FROM sqlite_master")}
    db.close()
    return found


@pytest.fixture
def source(tmp_path):
    file = tmp_path / "clinic.db"
    db = sqlite3.connect(file)
    db.executescript("""
CREATE TABLE pat (id INTEGER PRIMARY KEY AUTOINCREMENT, nm TEXT, phone TEXT);
INSERT INTO pat VALUES (1, 'Орлов', '+7 900'), (2, 'Волков', '+7 901'), (3, 'Жуков', '+7 902');
CREATE VIEW phones AS SELECT nm, phone FROM pat;""")
    db.close()
    return file


def test_mart_has_only_the_views(task, source, tmp_path):
    task.make_mart(source, VIEWS, tmp_path / "mart.db")
    assert names(tmp_path / "mart.db") == {"v_visits", "v_plan"}, "В витрине лишнее или чего-то нет"
    db = sqlite3.connect(tmp_path / "mart.db")
    cursor = db.execute("SELECT * FROM v_visits ORDER BY visit_id")
    assert [c[0] for c in cursor.description] == ["visit_id", "branch", "revenue"] and cursor.fetchall() == [(1, "Невский", 100), (2, "Невский", 200), (3, "Невский", 300)]
    db.close()
    assert "Орлов".encode() not in (tmp_path / "mart.db").read_bytes(), "Фамилия осталась внутри файла"


def test_source_is_not_changed(task, source, tmp_path):
    task.make_mart(source, VIEWS, tmp_path / "mart.db")
    assert not names(source) & {"v_visits", "v_plan"}, "В рабочей базе появились наши представления"


def test_mart_is_replaced_or_stays(task, source, tmp_path):
    target = tmp_path / "mart.db"
    task.make_mart(source, VIEWS, target)
    task.make_mart(source, "CREATE VIEW v_plan AS SELECT 7 AS plan;", target)
    assert names(target) == {"v_plan"}, "Вторая сборка заменяет первую"
    with pytest.raises(sqlite3.Error):
        task.make_mart(source, "CREATE VIEW v_visits AS SELECT 1 AS a; CREATE VIEW v_plan AS SELECT * FROM no_such_table;", target)
    assert names(target) == {"v_plan"}, "Сборка упала и испортила рабочую витрину"


@pytest.fixture
def path(tmp_path):
    file = tmp_path / "витрина 1.db"
    db = sqlite3.connect(file)
    db.executescript("""CREATE TABLE v_visits (visit_id INTEGER, branch TEXT, revenue INTEGER);
INSERT INTO v_visits VALUES (1, 'Невский', 100), (2, 'Невский', 200), (3, 'Невский', 300);""")
    db.close()
    return file


@pytest.mark.parametrize("sql, rows", [
    ("SELECT SUM(revenue) FROM v_visits", [(600,)]), ("select branch, count(*) from v_visits group by 1", [("Невский", 3)]),
    ("WITH big AS (SELECT * FROM v_visits WHERE revenue > 100) SELECT COUNT(*) FROM big", [(2,)]), ("SELECT 'DELETE and update'", [("DELETE and update",)])])
def test_good_queries(task, path, sql, rows):
    assert task.safe_run(path, sql)[1] == rows


@pytest.mark.parametrize("sql", ["DELETE FROM v_visits", "DROP TABLE v_visits", "SELECT 1; DELETE FROM v_visits", "PRAGMA table_info(v_visits)", "ATTACH 'x.db' AS x",
                                 "WITH x AS (SELECT 1) DELETE FROM v_visits", "CREATE TABLE t (a)", "REPLACE INTO v_visits VALUES (1, 'a', 1)"])
def test_no_writing(task, path, sql):
    with pytest.raises(PermissionError):
        task.safe_run(path, sql)
    assert task.safe_run(path, "SELECT COUNT(*) FROM v_visits")[1] == [(3,)]


def test_a_part_does_not_look_like_the_whole(task, path):
    assert len(task.safe_run(path, "SELECT * FROM v_visits", limit=3)[1]) == 3
    with pytest.raises(ValueError, match="2"):
        task.safe_run(path, "SELECT * FROM v_visits", limit=2)


def test_time_and_memory(task, path):
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        task.safe_run(path, "WITH RECURSIVE x(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM x WHERE n < 5000000) SELECT COUNT(*) FROM x", seconds=0.1)
    assert time.monotonic() - started < 3
    with pytest.raises(Exception):
        task.safe_run(path, "SELECT length(randomblob(50000000))")


def test_error_text_for_the_model(task, path):
    with pytest.raises(sqlite3.OperationalError, match="no such column: amount"):
        task.safe_run(path, "SELECT amount FROM v_visits")


START = [{"role": "user", "content": "Вопрос"}]


def out(status, sql="SELECT x", error="", **more):
    return {"status": status, "sql": sql, "columns": [], "rows": [], "error": error, "reason": "", "text": f"```{sql}```", **more}


def play(task, results, **kwargs):
    seen = []

    def answer(messages, model, run):
        seen.append([dict(m) for m in messages])
        if len(seen) > 5:
            pytest.fail("Повторы не кончаются")
        return dict(results[min(len(seen), len(results)) - 1])
    messages = [dict(m) for m in START]
    result = task.repair(messages, lambda m: "", answer, lambda sql: ([], []), **kwargs)
    assert messages == START, "Список messages изменён: следующий вопрос получит чужую переписку"
    return result, seen


def test_repair_uses_the_error(task):
    result, seen = play(task, [out("error", error="OperationalError: no such column: x"), out("answer", "SELECT 1")])
    assert result["status"] == "answer" and result["attempts"] == 2
    assert [m["role"] for m in seen[1]] == ["user", "assistant", "user"]
    assert "SELECT x" in seen[1][1]["content"] and "no such column: x" in seen[1][2]["content"]


def test_repair_stops(task):
    result, seen = play(task, [out("error", "SELECT 1", "E: 1"), out("error", "SELECT 2", "E: 2"), out("error", "SELECT 3", "E: 3")], attempts=1)
    assert result["status"] == "error" and result["attempts"] == 2 == len(seen)
    result, seen = play(task, [out("error", error="E: x")], attempts=4)
    assert len(seen) == 2, "Тот же SQL пришёл снова: дальше повторять бесполезно"


def test_forbidden_is_not_repeated(task):
    result, seen = play(task, [out("error", error="PermissionError: no access: pat")], attempts=3)
    assert len(seen) == 1 and result["status"] == "refuse" and result["reason"] == "нет доступа"


def test_forbidden_after_a_repeat(task):
    result, seen = play(task, [out("error", "SELECT 1", "E: 1"), out("error", "SELECT 2", "PermissionError: no"), out("answer", "SELECT 3")], attempts=3)
    assert len(seen) == 2 and result["status"] == "refuse" and result["attempts"] == 2, "Отказ в доступе после повтора — тоже конец"


def test_good_answer_is_not_repeated(task):
    assert play(task, [out("answer")])[0]["attempts"] == 1 and play(task, [out("refuse")])[0]["attempts"] == 1
