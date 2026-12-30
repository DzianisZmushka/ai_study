import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

LAYER = json.loads(Path(__file__).resolve().parents[1].joinpath("layer.json").read_text(encoding="utf-8"))


def test_explain(task):
    assert task.explain({"metric": "выручка", "from": "2025-01", "to": "2025-03"}, LAYER) == (
        "Посчитано: выручка — стоимость оказанных услуг, даже если за них ещё не заплатили, ₽. Период: 2025-01 — 2025-03.")
    assert task.explain({"metric": "доля неявок", "from": "2025-03", "to": "2025-03", "top": 0}, LAYER).endswith("приёмов, %. Период: 2025-03.")


def test_one_point_after_the_unit(task):
    assert ", шт. Период:" in task.explain({"metric": "приёмы"}, LAYER) and ", чел. Период:" in task.explain({"metric": "пациенты"}, LAYER)


def test_explain_open_period(task):
    assert "Период: 2025-06 — 2025-12." in task.explain({"metric": "приёмы", "from": "2025-06", "to": ""}, LAYER)
    assert "Период: 2024-01 — 2025-12." in task.explain({"metric": "приёмы", "filters": None}, LAYER)


def test_explain_filters_and_top(task):
    text = task.explain({"metric": "выручка", "from": "2025-03", "to": "2025-03", "filters": {"филиал": ["Невский", "Озерки"], "врач": ["Гусев"]}}, LAYER)
    assert "Период: 2025-03; филиал: Невский, Озерки; врач: Гусев." in text
    assert "; показаны первые 3." in task.explain({"metric": "выручка", "by": ["врач"], "top": 3}, LAYER)
    assert "; показаны последние 2." in task.explain({"metric": "выручка", "by": ["врач"], "top": 2, "order": "asc"}, LAYER)


def test_warning_about_late_money(task):
    r = {"metric": "оплаты", "from": "2025-01", "to": "2025-12"}
    assert task.explain(r, LAYER, "2025-12").endswith(" Внимание: за приёмы 2025-12 страховые заплатили ещё не всё.")
    assert "Внимание" in task.explain({"metric": "оплаты"}, LAYER, "2025-12"), "Конец не задан — значит, месяц входит"
    assert "Внимание" not in task.explain(r | {"to": "2025-11"}, LAYER, "2025-12") and "Внимание" not in task.explain(r | {"metric": "выручка"}, LAYER, "2025-12")
    assert "Внимание: за приёмы 2025-11" in task.explain(r, LAYER, "2025-11"), "Период идёт дальше неполного месяца"
    assert "Внимание" not in task.explain(r, LAYER)


@pytest.mark.parametrize("columns, rows, name", [
    (["выручка"], [(5,)], "number"), (["филиал", "выручка"], [("а", 5), ("б", 7)], "bars"), (["месяц", "выручка"], [("2025-01", 5), ("2025-02", 7)], "line"),
    (["филиал", "выручка"], [("а", 5)], "table"), (["филиал", "выручка"], [("а", 5), ("б", None)], "table"), (["год", "город", "выручка"], [("2024", "а", 5), ("2025", "б", 7)], "table"),
    (["врач", "выручка"], [(str(i), i) for i in range(21)], "table"), (["врач", "филиал"], [("а", "б"), ("в", "г")], "table"), (["врач", "уволен"], [("а", True), ("б", False)], "table"), (["выручка"], [], "table")])
def test_form(task, columns, rows, name):
    assert task.form(columns, rows) == name


def draw(task, rows, unit="₽", **kwargs):
    root = ET.fromstring(task.bars(rows, unit, **kwargs))
    boxes = [e for e in root.iter() if e.tag.endswith("rect") and e.get("class") == "bar"]
    return root, [(float(b.get("x")), float(b.get("width"))) for b in boxes], " | ".join("".join(e.itertext()) for e in root.iter() if e.tag.endswith("text"))


def test_bars_begin_at_zero(task):
    _, boxes, _ = draw(task, [("а", 100), ("б", 98), ("в", 0)])
    widths = [w for _, w in boxes]
    assert widths[0] >= 200 and widths[1] / widths[0] == pytest.approx(0.98, abs=0.01), "100 и 98 на рисунке почти равны. Если нет, ось начинается не с нуля"
    assert widths[2] == pytest.approx(0, abs=0.01) and len({x for x, _ in boxes}) == 1


def test_bars_equal_and_empty(task):
    assert len(draw(task, [("а", 5), ("б", 5)])[1]) == 2 and draw(task, [("а", 0)])[1][0][1] == pytest.approx(0, abs=0.01)


def test_negative(task):
    _, boxes, _ = draw(task, [("а", 200), ("возврат", -100)])
    (x1, w1), (x2, w2) = boxes
    assert w2 / w1 == pytest.approx(0.5, abs=0.01) and x2 + w2 == pytest.approx(x1, abs=0.5), "Отрицательный столбец заканчивается на нулевой линии"
    assert x2 >= 0, "Отрицательный столбец вышел за левый край"


def test_values_are_readable(task):
    _, _, text = draw(task, [("Невский", 3891360.0), ("Озерки", 17.28)])
    assert "3 891 360 ₽" in text and "17,3 ₽" in text and "Невский" in text
    assert "250 шт." in draw(task, [("а", 250), ("б", 1)], "шт.")[2]


def test_names_are_escaped(task):
    assert '<b> & "Ко"' in draw(task, [('<b> & "Ко"', 5), ("б", 1)])[2]


def test_fits(task):
    root, boxes, _ = draw(task, [("Внутривенная инъекция", 5_000_000), ("б", 1)], width=640)
    assert root.get("viewBox") and root.get("role") == "img" and any(e.tag.endswith("title") for e in root.iter())
    assert all(0 <= x and x + w <= float(root.get("viewBox").split()[2]) for x, w in boxes)
