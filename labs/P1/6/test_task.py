import pytest


def run(marks):
    """+ right, - wrong; a capital letter after it: A without a person, R to a person"""
    return [{"file": f"{i}.txt", "wrong": [] if m[0] == "+" else ["total"], "status": "auto" if m[1] == "A" else "review"}
            for i, m in enumerate(marks.split())]


def test_compare(task):
    r = task.compare(run("+A -R -A +R"), run("+A +A -R -R"))
    assert r == {"fixed": ["1.txt"], "broken": ["3.txt"], "auto": 0, "hidden": -1}


def test_order_and_files(task):
    base, new = run("+A -A"), run("+A +A")
    assert task.compare(base, new[::-1])["fixed"] == ["1.txt"]
    with pytest.raises(ValueError):
        task.compare(base, new[:1])


@pytest.mark.parametrize("base, new, answer", [
    ("-R -R +A", "+A +A +A", "брать"), ("+A -R", "+A -R", "не видно"), ("+A -R", "-R +A", "не видно"),
    ("+A +A -R", "-R -R +A", "не брать"), ("-R -R -R", "+A +A -A", "не брать")])
def test_decide(task, base, new, answer):
    assert task.decide(task.compare(run(base), run(new))) == answer


def test_table(task):
    lines = task.table([
        {"name": "v1", "change": "—", "rows": run("+A -R -R")},
        {"name": "v2", "change": "сильная модель", "rows": run("+A +A -A")},
        {"name": "v3", "change": "промпт", "rows": run("+A +A -R")}]).splitlines()
    assert lines[0].startswith("| Версия |") and set(lines[1]) <= set("|-: ")
    assert lines[2] == "| v1 | — | 1 из 3 | 1 из 3 | 0 | baseline |"
    assert lines[3] == "| v2 | сильная модель | 2 из 3 | 3 из 3 | 1 | не брать |"
    assert lines[4] == "| v3 | промпт | 2 из 3 | 2 из 3 | 0 | брать |", "Сравнивай с последней принятой версией"
