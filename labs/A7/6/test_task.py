import json

import pytest

GOOD = {"supplier": "ООО Ромашка", "total": 12400.5, "currency": "RUB", "due": "2026-03-15"}


def raw(**changes):
    return json.dumps(GOOD | changes, ensure_ascii=False)


def test_good(task):
    assert task.check(raw()) == []
    assert task.check(raw(due=None, total=98000)) == []


def test_wrapped(task):
    assert task.check("```json\n" + raw() + "\n```") == ["not_json"], "Обёртка — нарушение: другой потребитель на ней упадёт"
    assert task.check("Вот данные: " + raw()) == ["not_json"]
    assert task.check("[]") == ["not_object"]


def test_number_as_text(task):
    assert task.check(raw(total="12 400,50")) == ["type:total"], "Молчаливая чистка превратит 12 400,50 в 1240050"
    assert task.check(raw(total=True)) == ["type:total"]


def test_fields(task):
    data = {k: v for k, v in GOOD.items() if k != "due"} | {"payment_due": "2026-03-15"}
    assert sorted(task.check(json.dumps(data))) == ["extra:payment_due", "missing:due"]


def test_null(task):
    assert task.check(raw(supplier=None)) == ["type:supplier"]


def test_values(task):
    assert task.check(raw(currency="руб.")) == ["value:currency"]
    for due in ("15.03.2026", "2026-02-30", "20260315"):
        assert task.check(raw(due=due)) == ["value:due"], due


def test_gate(task):
    old = [raw()] * 99 + ["oops"]
    new = [raw()] * 98 + ["oops", raw(currency="руб.")]
    report = task.gate(old, new)
    assert report["old"] == pytest.approx(0.01) and report["new"] == pytest.approx(0.02)
    assert report["broken"] == [98] and report["codes"] == {"not_json": 1, "value:currency": 1}
    assert report["release"] is False, "2% укладываются в границу, но старая модель нарушала вдвое реже"
    assert task.gate(old, old)["release"] is True


def test_gate_limit(task):
    half = [raw(), "oops"]
    assert task.gate(half, half)["release"] is False


def test_same_inputs(task):
    for old, new in (([], []), ([raw()], [raw(), raw()])):
        with pytest.raises(ValueError):
            task.gate(old, new)
