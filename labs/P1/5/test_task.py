import pytest

TRUTH = {"supplier": "ООО «Тепло Дом»", "number": None, "total": 1200.0}


def row(file="a.txt", status="auto", traps=(), **got):
    fields = None if got.get("fields", 1) is None else {**TRUTH, **got}
    return {"file": file, "fields": fields, "problems": [], "status": status, "truth": TRUTH, "traps": list(traps)}


@pytest.mark.parametrize("truth, got, answer", [
    (1, 1.0, "right"), (0.3, 0.1 + 0.2, "right"), (10, 11, "wrong"), ("А-1", None, "missed"), (None, 0, "invented"),
    (None, None, "right"), ("ООО «Тепло Дом»", 'ооо "ТеплоДом"', "right"), ("А-1", "А-2", "wrong"), (5, 0, "wrong")])
def test_kind(task, truth, got, answer):
    assert task.kind(truth, got) == answer


def test_fields(task):
    r = task.report([row(), row(number="7"), row(total=None), row(total=5)])
    assert r["fields"]["number"] == {"right": 3, "wrong": 0, "missed": 0, "invented": 1}
    assert r["fields"]["total"] == {"right": 2, "wrong": 1, "missed": 1, "invented": 0}
    assert r["full"] == 1


def test_errors_nobody_saw(task):
    r = task.report([row("1"), row("2", total=5), row("3", supplier="Я"), row("4", "review", total=5), row("5", "review")])
    assert (r["auto"], r["auto_bad"], r["money"], r["extra_work"]) == (3, 2, ["2"], 1)


def test_no_answer(task):
    r = task.report([row(status="review", fields=None)])
    assert r["fields"]["total"]["missed"] == 1 and r["fields"]["number"]["right"] == 1 and r["full"] == 0


def test_traps(task):
    r = task.report([row(traps=["спор", "опечатка"]), row(traps=["спор"], total=1), row()])
    assert r["traps"] == {"спор": (1, 2), "опечатка": (1, 1), "нет": (1, 1)}
