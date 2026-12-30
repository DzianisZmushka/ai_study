import pytest


def rows(places: dict[int, list], ms=300):
    return [{"fact": fact, "ask": f"{fact}-{n}", "place": place, "ms": ms} for fact, row in places.items() for n, place in enumerate(row)]


def test_shares(task):
    assert task.shares(rows({1: [1, 4, 5, None], 2: [3, 3, 1, 2]}), 4) == {1: 0.5, 2: 1.0}


def test_not_found_is_a_miss(task):
    r = task.compare(rows({1: [None] * 4}), rows({1: [None, 1, 9, None]}), 4, 1000)
    assert (r["hits"], r["of"], r["change"], r["better"]) == (1, 4, 0.25, [1])


def test_same_questions(task):
    with pytest.raises(ValueError):
        task.compare(rows({1: [1, 1]}), rows({1: [1, 1], 2: [1, 1]}), 4, 1000)


def test_order_does_not_matter(task):
    base, new = rows({1: [1, None], 2: [9, 9]}), rows({1: [1, 1], 2: [1, 9]})
    assert task.compare(base, new, 4, 1000) == task.compare(base, new[::-1], 4, 1000)


def test_clear_win(task):
    r = task.compare(rows({n: [9] * 4 for n in range(20)}), rows({n: [1] * 4 for n in range(20)}), 4, 1000)
    assert (r["change"], r["low"], r["high"], r["decision"], r["worse"]) == (1, 1, 1, "брать", [])


def test_three_facts_are_not_a_proof(task):
    base = {n: [1] * 4 for n in range(20)} | {n: [None] * 4 for n in range(3)}
    new = {n: [1] * 4 for n in range(20)}
    r = task.compare(rows(base), rows(new), 4, 1000)
    assert r["decision"] == "не видно", "исправлены 12 вопросов, но это три факта из двадцати: удача трёх документов"
    assert r["change"] == pytest.approx(0.15) and r["low"] == 0 and r["better"] == [0, 1, 2]


def test_worse(task):
    r = task.compare(rows({n: [1] * 4 for n in range(20)}), rows({n: [1, 9, 9, 9] for n in range(20)}), 4, 1000)
    assert (r["decision"], r["worse"][:2]) == ("не брать", [0, 1])


def test_too_slow(task):
    base, new = {n: [9] * 4 for n in range(20)}, {n: [1] * 4 for n in range(20)}
    assert task.compare(rows(base), rows(new, ms=4000), 4, 3000)["decision"] == "не брать"


def test_median(task):
    new = rows({1: [1] * 5})
    for row, ms in zip(new, (100, 200, 300, 400, 90000)):
        row["ms"] = ms
    assert task.compare(rows({1: [1] * 5}), new, 4, 1000)["ms"] == 300
