import pytest

# 8 ordinary messages, 2 complaints; the classifier calls almost everything ordinary
PAIRS = [("обычное", "обычное")] * 8 + [("жалоба", "обычное"), ("жалоба", "жалоба")]


def test_precision_and_recall_differ(task):
    r = task.report(PAIRS)
    assert r["обычное"]["precision"] == pytest.approx(8 / 9) and r["обычное"]["recall"] == 1
    assert r["жалоба"]["precision"] == 1 and r["жалоба"]["recall"] == 0.5
    assert r["жалоба"]["f1"] == pytest.approx(2 / 3) and r["жалоба"]["n"] == 2


def test_label_nobody_got(task):
    r = task.report([("а", "б"), ("б", "б")])
    assert r["а"] == {"precision": None, "recall": 0, "f1": 0.0, "n": 1}


def test_macro_sees_the_rare_label(task):
    assert task.macro_f1(PAIRS) == pytest.approx((16 / 17 + 2 / 3) / 2)
    assert task.macro_f1([("а", "а")] * 9 + [("б", "а")]) < 0.5


def test_fields(task):
    pairs = [({"total": 100, "vat": None}, {"total": 100, "vat": 0}),
             ({"total": 200, "vat": 40}, {"total": 240}),
             ({"total": 300, "vat": None}, {"total": 300, "vat": None})]
    assert task.fields(pairs) == {"total": {"right": 2, "wrong": 1, "missed": 0, "invented": 0},
                                  "vat": {"right": 1, "wrong": 0, "missed": 1, "invented": 1}}


def test_lost_answer(task):
    assert task.fields([({"total": 5}, {})])["total"]["missed"] == 1
