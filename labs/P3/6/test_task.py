import json
import sqlite3
from pathlib import Path

import pytest

LAYER = json.loads(Path(__file__).resolve().parents[1].joinpath("layer.json").read_text(encoding="utf-8"))


@pytest.fixture
def run(task):
    db = sqlite3.connect(":memory:")
    db.executescript("""
CREATE TABLE v_visits (month TEXT, year TEXT, hour INTEGER, branch TEXT, city TEXT, doctor TEXT, specialty TEXT, status TEXT, patient_id INTEGER, source TEXT, revenue REAL);
CREATE TABLE v_services (month TEXT, year TEXT, branch TEXT, city TEXT, doctor TEXT, specialty TEXT, service TEXT, service_group TEXT, qty INTEGER, revenue REAL);
INSERT INTO v_visits VALUES ('2025-01', '2025', 9, 'Невский', 'Санкт-Петербург', 'Аверина', 'терапевт', 'приём', 1, 'сайт', 100),
 ('2025-02', '2025', 10, 'Озерки', 'Санкт-Петербург', 'Белкин', 'хирург', 'приём', 1, 'сайт', 300),
 ('2025-03', '2025', 11, 'Уралмаш', 'Екатеринбург', 'Гусев', 'хирург', 'приём', 2, 'сайт', 200),
 ('2025-03', '2025', 11, 'Уралмаш', 'Екатеринбург', 'Гусев', 'хирург', 'неявка', 3, 'сайт', 0),
 ('2024-03', '2024', 8, 'Академгородок', 'Новосибирск', 'Гусев', 'хирург', 'приём', 3, 'сайт', 200),
 ('2026-01', '2026', 9, 'Невский', 'Санкт-Петербург', 'Аверина', 'терапевт', 'приём', 4, 'сайт', 5000);
INSERT INTO v_services VALUES ('2025-01', '2025', 'Невский', 'Санкт-Петербург', 'Аверина', 'терапевт', 'ЭКГ', 'диагностика', 2, 100),
 ('2025-02', '2025', 'Озерки', 'Санкт-Петербург', 'Белкин', 'хирург', 'Перевязка', 'процедуры', 3, 300);""")

    def query(**request):
        sql, params = task.build(request, LAYER)
        cursor = db.execute(sql, params)
        query.columns = [c[0] for c in cursor.description]
        return cursor.fetchall()
    yield query
    db.close()


def test_one_number(run):
    assert run(metric="выручка") == [(800,)], "Январь 2026 вне периода слоя: без from и to границы берутся из layer['period']"
    assert run(metric="приёмы", by=None, filters={}, top=None) == [(4,)], "Условие status = 'приём' из слоя потеряно"


def test_period_includes_both_ends(run):
    r = run(metric="выручка", **{"from": "2025-02", "to": "2025-03"})
    assert r == [(500,)], "Февраль и март 2025 вместе — 500"
    assert run(metric="выручка", to="2024-12") == [(200,)]
    assert run(metric="выручка", **{"from": "2025-03", "to": ""}) == [(200,)], "Пустой конец берётся из слоя"


def test_several_values(run):
    assert run(metric="выручка", filters={"филиал": ["Невский", "Озерки"]}) == [(400,)], "Два филиала вместе — 400"
    assert run(metric="выручка", filters={"филиал": []}) == [(800,)], "Пустой список — фильтра нет"


def test_view_is_chosen_by_dimensions(run):
    assert run(metric="выручка", by=["услуга"]) == [("Перевязка", 300), ("ЭКГ", 100)], "Услуги есть только в v_services"
    assert run(metric="выручка", by=["источник"]) == [("сайт", 800)]


def test_names_and_order(run):
    assert run(metric="выручка", by=["филиал"]) == [("Озерки", 300), ("Академгородок", 200), ("Уралмаш", 200), ("Невский", 100)]
    assert run.columns == ["филиал", "выручка"]
    assert [r[0] for r in run(metric="выручка", by=["месяц"])] == ["2024-03", "2025-01", "2025-02", "2025-03"], "Месяцы идут по времени"
    assert run(metric="выручка", by=["год", "город"])[0] == ("2024", "Новосибирск", 200)


def test_top(run):
    assert [r[0] for r in run(metric="выручка", by=["филиал"], order="asc")] == ["Невский", "Академгородок", "Уралмаш", "Озерки"], "order работает и без top"
    assert run(metric="выручка", by=["месяц"], top=1) == [("2025-02", 300)], "Лучший месяц, а не самый ранний"
    assert run(metric="выручка", by=["филиал"], top=2, order="asc") == [("Невский", 100), ("Академгородок", 200)]


def test_all_rows_without_top(task):
    sql, _ = task.build({"metric": "выручка", "by": ["врач"]}, LAYER)
    assert "limit" not in sql.lower(), "Врачей 18, а LIMIT молча покажет не всех"


def test_values_go_to_params(task):
    sql, params = task.build({"metric": "выручка", "filters": {"филиал": ["Невский"]}, "from": "2025-01"}, LAYER)
    assert "Невский" not in sql and "2025-01" not in sql and {"Невский", "2025-01"} <= set(params)


@pytest.mark.parametrize("request_, word", [({"metric": "прибыль"}, "прибыль"), ({"metric": "выручка", "by": ["погода"]}, "погода"),
                                            ({"metric": "оплаты", "by": ["врач"]}, "врач"), ({"metric": "неявки", "filters": {"услуга": ["ЭКГ"]}}, "услуга")])
def test_unknown_words(task, request_, word):
    with pytest.raises(ValueError, match=word):
        task.build(request_, LAYER)


@pytest.mark.parametrize("request_, word", [({"metric": "выручка", "filters": {"город": ["Казань"]}}, "Казань"), ({"metric": "выручка", "from": "2023-01", "to": "2023-12"}, "2023-01"),
                                            ({"metric": "выручка", "from": "2025-06", "to": "2026-03"}, "2026-03"), ({"metric": "выручка", "filters": {"год": ["2023"]}}, "2023"),
                                            ({"metric": "выручка", "filters": {"месяц": ["2026-01"]}}, "2026-01")])
def test_no_such_data(task, request_, word):
    with pytest.raises(LookupError, match=word):
        task.build(request_, LAYER)
