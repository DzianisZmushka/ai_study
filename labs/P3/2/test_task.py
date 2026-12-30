import importlib.util
import sqlite3
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("p3_make_db", Path(__file__).resolve().parents[1] / "make_db.py")
make_db = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_db)


@pytest.fixture
def db(task):
    db = sqlite3.connect(":memory:")
    db.executescript(make_db.SCHEMA + """
INSERT INTO branch VALUES (1, 'Невский', 'Санкт-Петербург', 3), (4, 'Академгородок', 'Новосибирск', 7);
INSERT INTO doc VALUES (1, 'Аверина', 'ТЕРАПЕВТ', 1, NULL), (2, 'Белкин', 'зубной', 4, NULL), (3, 'Гусев', 'УЗИ ', 1, NULL), (4, 'Ершов', 'Терапевт ', 1, NULL);
INSERT INTO pat VALUES (1, 'Орлов А.', '+7 900 1', '1980-01-01', 'сайт', 0, NULL), (2, 'Орлов Артём', '+7 900 2', '1980-01-01', 'реклама', 0, 1), (3, 'Тест', '', '', 'сайт', 1, NULL);
INSERT INTO svc VALUES (1, 'Приём терапевта', 'приём', 220000), (2, 'ЭКГ', 'диагностика', 120000);
INSERT INTO visit VALUES (1, 1, 1, 1, '2025-03-10 09:00', 1, 'ОРВИ', NULL), (2, 2, 2, 4, '2025-03-31 20:30', 1, 'кариес', NULL),
  (3, 1, 3, 1, '2025-03-11 09:00', 2, NULL, NULL), (4, 1, 4, 1, '2025-03-12 09:00', 1, 'ОРВИ', '2025-03-13'),
  (5, 3, 1, 1, '2025-03-12 10:00', 1, 'ОРВИ', NULL), (6, 1, 1, 1, '2025-03-14 10:00', 1, 'ОРВИ', NULL), (7, 1, 1, 1, '2025-03-15 10:00', 0, NULL, NULL);
INSERT INTO visit_svc VALUES (1, 1, 1, 220000), (1, 2, 1, 120000), (2, 1, 1, 200000), (3, 1, 1, 220000), (4, 1, 1, 220000), (5, 1, 1, 220000);
INSERT INTO pay VALUES (1, 1, '2025-03-10 09:40', 1700, 'card', 'A'), (2, 1, '2025-03-10 09:41', 1700, 'card', 'B'), (3, 1, '2025-03-10 09:41', 1700, 'card', 'B'),
  (4, 2, '2025-04-30 21:00', 2000, 'ins', 'C'), (5, 5, '2025-03-12 11:00', 2200, 'cash', 'D'), (6, 1, '2025-03-12 09:00', -500, 'cash', 'E'), (7, 4, '2025-03-12 11:00', 2200, 'cash', 'F');
INSERT INTO plan VALUES (1, '2025-03', 285);""")
    db.executescript(task.VIEWS)
    yield db
    db.close()


def one(db, sql):
    return db.execute(sql).fetchone()[0]


def test_deleted_and_tests(db):
    got = [r[0] for r in db.execute("SELECT visit_id FROM v_visits ORDER BY 1")]
    assert 4 not in got, "Удалённый визит 4 попал в витрину"
    assert 5 not in got, "Визит тестового пациента попал в витрину"
    assert not db.execute("SELECT * FROM v_services WHERE visit_id IN (4, 5)").fetchall(), "То же для услуг"
    assert not db.execute("SELECT * FROM v_payments WHERE amount = 2200").fetchall(), "То же для оплат"


def test_visits_without_services_stay(db):
    got = {r[0] for r in db.execute("SELECT visit_id FROM v_visits")}
    assert {6, 7} <= got, "Визиты 6 и 7 без услуг пропали: их съел JOIN"


def test_revenue_in_rubles(db):
    assert one(db, "SELECT revenue FROM v_visits WHERE visit_id = 1") == 3400, "Визит 1 стоит 3400 рублей"
    assert one(db, "SELECT SUM(revenue) FROM v_services WHERE visit_id = 1") == 3400


def test_kopecks_are_not_lost(db):
    db.execute("UPDATE visit_svc SET amt = 199950 WHERE visit_id = 2")
    assert one(db, "SELECT revenue FROM v_visits WHERE visit_id = 2") == one(db, "SELECT SUM(revenue) FROM v_services WHERE visit_id = 2") == 1999.5, "Деление целых отбросило копейки"


def test_revenue_only_of_done_visits(db):
    assert one(db, "SELECT revenue FROM v_visits WHERE visit_id = 3") == 0, "Пациент не пришёл, выручки нет"
    assert one(db, "SELECT SUM(revenue) FROM v_visits WHERE visit_id = 6") == 0, "Нет услуг: 0, а не NULL"
    assert not db.execute("SELECT * FROM v_services WHERE visit_id = 3").fetchall(), "В v_services только услуги состоявшихся приёмов"


def test_local_time(db):
    got = db.execute("SELECT day, month, year, hour FROM v_visits WHERE visit_id = 2").fetchone()
    assert got == ("2025-04-01", "2025-04", "2025", 3), "20:30 UTC 31 марта — это 03:30 1 апреля в Новосибирске"
    assert one(db, "SELECT month FROM v_payments WHERE amount = 2000") == "2025-05", "У оплат тоже местное время"


def test_specialty(db):
    got = dict(db.execute("SELECT doctor, specialty FROM v_visits").fetchall())
    assert got == {"Аверина": "терапевт", "Белкин": "стоматолог", "Гусев": "врач УЗИ"}


@pytest.mark.parametrize("typed, right", [("терапевт", "терапевт"), ("Терапевт ", "терапевт"), ("Хирург", "хирург"), ("Кардиолог", "кардиолог"),
                                          ("стоматолог", "стоматолог"), ("узи", "врач УЗИ"), ("УЗИ ", "врач УЗИ"), ("врач УЗИ", "врач УЗИ")])
def test_all_names_of_specialties(db, typed, right):
    db.execute("UPDATE doc SET spec = ? WHERE id = 1", (typed,))
    assert one(db, "SELECT specialty FROM v_visits WHERE visit_id = 1") == right
    assert one(db, "SELECT specialty FROM v_services WHERE visit_id = 1") == right


def test_statuses(db):
    got = []
    for number in range(4):
        db.execute("UPDATE visit SET st = ? WHERE id = 6", (number,))
        got.append(one(db, "SELECT status FROM v_visits WHERE visit_id = 6"))
    assert got == ["запись", "приём", "неявка", "отмена"]


def test_new_year(db):
    db.execute("UPDATE visit SET ts = '2024-12-31 22:00' WHERE id = 1")
    db.execute("UPDATE pay SET ts = '2024-12-31 22:40' WHERE id = 1")
    for view, key in (("v_visits", "visit_id"), ("v_services", "visit_id"), ("v_payments", "payment_id")):
        got = db.execute(f"SELECT day, month, year FROM {view} WHERE {key} = 1").fetchone()
        assert got == ("2025-01-01", "2025-01", "2025"), f"{view}: в Петербурге уже 1 января 2025 года"


def test_two_cards_one_patient(db):
    rows = db.execute("SELECT patient_id, source FROM v_visits WHERE visit_id IN (1, 2)").fetchall()
    assert rows == [(1, "сайт"), (1, "сайт")], "Карта 2 склеена с картой 1: это один пациент, источник берём из главной карты"


def test_payment_loaded_twice(db):
    assert one(db, "SELECT COUNT(*) FROM v_payments WHERE amount = 1700") == 2, "A и B — две оплаты, третья строка — повтор B"
    assert one(db, "SELECT SUM(amount) FROM v_payments WHERE month = '2025-03'") == 2900, "Возврат −500 остаётся"
    assert {r[0] for r in db.execute("SELECT method FROM v_payments")} == {"карта", "наличные", "страховая"}


def test_plan(db):
    assert db.execute("SELECT branch, city, month, year, plan FROM v_plan").fetchall() == [("Невский", "Санкт-Петербург", "2025-03", "2025", 285000)]


def test_columns_and_private_data(db):
    names = {v: [c[0] for c in db.execute(f"SELECT * FROM {v}").description] for v in ("v_visits", "v_services", "v_payments", "v_plan")}
    assert names["v_visits"] == ["visit_id", "day", "month", "year", "hour", "branch", "city", "doctor", "specialty", "status", "patient_id", "source", "revenue"]
    assert names["v_services"] == ["visit_id", "day", "month", "year", "branch", "city", "doctor", "specialty", "service", "service_group", "qty", "revenue"]
    assert names["v_payments"] == ["payment_id", "day", "month", "year", "branch", "city", "method", "amount"]
