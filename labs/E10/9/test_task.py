import subprocess
import sys

import pytest

PEOPLE = [f"user{i}" for i in range(4000)]


def test_canary_is_stable_and_grows(task):
    chosen = {s: {u for u in PEOPLE if task.in_canary(u, "qwen-4b", s)} for s in (0, 0.05, 0.25, 1)}
    assert chosen[0.05] == {u for u in PEOPLE if task.in_canary(u, "qwen-4b", 0.05)}, "Человек видит то одну модель, то другую"
    assert chosen[0] == set() and len(chosen[1]) == 4000
    assert 120 <= len(chosen[0.05]) <= 280 and 850 <= len(chosen[0.25]) <= 1150
    assert chosen[0.05] <= chosen[0.25], "При расширении никого не возвращают на старую модель"
    assert {u for u in PEOPLE if task.in_canary(u, "other", 0.05)} != chosen[0.05]


def test_canary_survives_a_restart(task):
    code = ("import importlib.util as u; s = u.spec_from_file_location('m', {!r}); m = u.module_from_spec(s); "
            "s.loader.exec_module(m); print([int(m.in_canary('user' + str(i), 'r', 0.5)) for i in range(50)])").format(task.__file__)
    after = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=30).stdout.strip()
    assert after == str([int(task.in_canary(f"user{i}", "r", 0.5)) for i in range(50)]), "После перезапуска деление другое"


def row(id, old, new, label=None):
    return {"id": id, "old": old, "new": new, "label": label}


def test_only_differences_are_labelled(task):
    rows = [row(i, "связь", "связь") for i in range(1, 100)]
    rows += [row(100, "связь", "тариф"), row(101, "расторжение", "другое"), row(102, "оплата", "расторжение")]
    assert task.to_label(rows, {"расторжение"}) == [101, 102, 100]


def test_compare(task):
    rows = [row(1, "а", "а", "а"), row(2, "а", "б", "б"), row(3, "а", "б", "а"), row(4, "в", "б", "б"),
            row(5, "а", "б", "в"), row(6, "а", "а")]
    assert task.compare(rows) == {"fixed": [2, 4], "broken": [3],
                                  "topics": {"б": {"fixed": 2, "broken": 0}, "а": {"fixed": 0, "broken": 1}}}


def test_no_label_no_comparison(task):
    with pytest.raises(ValueError):
        task.compare([row(1, "а", "б")])


def test_next_share(task):
    def m(requests, bad):
        return {"requests": requests, "bad": bad}
    assert task.next_share(0.05, m(3800, 190), m(200, 10)) == 0.25, "5% плохих у обеих"
    assert task.next_share(0.05, m(3800, 190), m(200, 13)) == 0.25, "6,5% против 5%: в пределах допуска"
    assert task.next_share(0.05, m(3800, 190), m(200, 15)) == 0.0
    assert task.next_share(0.05, m(500, 25), m(30, 3)) == 0.05, "Тридцать запросов — рано судить"
    assert task.next_share(0.25, m(3000, 150), m(1000, 60)) == 1.0
    assert task.next_share(1.0, m(300, 15), m(4000, 200)) == 1.0
    assert task.next_share(0.25, m(100, 5), m(400, 20)) == 0.25, "Старой модели досталось мало запросов: сравнивать не с чем"
