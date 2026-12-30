import numpy as np


def piece(doc, score, access="all", date="2025-01-01", replaced_by=None):
    return {"doc": doc, "text": doc, "access": access, "date": date, "replaced_by": replaced_by,
            "vector": np.array([score, (1 - score ** 2) ** 0.5])}


Q = np.array([1.0, 0.0])
CLIENT, SALES = {"groups": ["all"]}, {"groups": ["all", "sales"]}
PRICES = [piece("2024", 0.9, date="2024-01-01", replaced_by="2025"), piece("2025", 0.8, date="2025-01-01", replaced_by="2026"),
          piece("2026", 0.7, date="2026-01-01")]


def names(found):
    return [p["doc"] for p in found]


def test_filter_before_search(task):
    pieces = [piece(f"s{i}", 0.9, "sales") for i in range(5)] + [piece("a", 0.5), piece("b", 0.6)]
    assert names(task.search(pieces, Q, CLIENT, 2)) == ["b", "a"]
    assert names(task.search(pieces, Q, SALES, 1)) == ["s0"]


def test_nothing_by_default(task):
    broken = piece("x", 0.9)
    del broken["access"]
    assert task.search([broken], Q, CLIENT, 5) == [], "Метку забыли: документ закрыт, а не открыт"
    assert task.search([piece("a", 0.9)], Q, {}, 5) == [], "Группы не пришли: не видно ничего"


def test_only_the_current_version(task):
    assert names(task.search(PRICES, Q, CLIENT, 5)) == ["2026"]


def test_in_the_past(task):
    assert names(task.search(PRICES, Q, CLIENT, 5, on="2025-07-01")) == ["2025"]
    assert names(task.search(PRICES, Q, CLIENT, 5, on="2023-07-01")) == []


def test_closed_new_version_does_not_hide_the_old(task):
    pieces = [piece("old", 0.9, replaced_by="new"), piece("new", 0.8, "sales")]
    assert names(task.search(pieces, Q, CLIENT, 5, on="2025-07-01")) == ["old"]
    assert names(task.search(pieces, Q, SALES, 5, on="2025-07-01")) == ["new"]
