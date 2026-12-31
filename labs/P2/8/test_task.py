import pytest

BASE = {"fact": 1, "right": False, "show": True, "leak": False, "evidence": "Недолив: 110 ₽", "docs": ["Топливо\nНедолив:\n110 ₽ за литр"],
        "pieces": ["недолив: 110 ₽ за литр"], "prompt": "Источники: Недолив: 110 ₽"}


@pytest.mark.parametrize("changes, expected", [
    ({}, "генерация"),
    ({"prompt": "Правила"}, "поиск"),
    ({"prompt": "Правила", "pieces": ["недолив: 1", "10 ₽"]}, "чанкинг"),
    ({"prompt": "", "pieces": [], "docs": ["Правила"]}, "нет в базе"),
    ({"right": True}, ""),
    ({"right": True, "show": False}, "зря скрыт"),
    ({"right": True, "prompt": ""}, ""),
    ({"leak": True, "show": False, "evidence": "41%"}, "утечка"),
    ({"evidence": None}, "выдумка"),
    ({"evidence": None, "show": False}, ""),
    ({"evidence": None, "right": True}, "")])
def test_cause(task, changes, expected):
    assert task.cause(BASE | changes) == expected


def test_what_the_user_saw_goes_first(task):
    rows = [BASE | {"fact": n, "prompt": "", "show": False} for n in (1, 2, 3)] + [BASE | {"fact": 4}, BASE | {"fact": 5, "right": True}]
    assert task.table(rows) == [{"cause": "генерация", "n": 1, "shown": 1, "facts": [4]}, {"cause": "поиск", "n": 3, "shown": 0, "facts": [1, 2, 3]}]


def test_leak_is_first(task):
    rows = [BASE | {"fact": n} for n in (1, 2)] + [BASE | {"fact": 3, "leak": True, "show": False}]
    assert [(g["cause"], g["n"]) for g in task.table(rows)] == [("утечка", 1), ("генерация", 2)]


def test_equal_shown(task):
    cut = BASE | {"prompt": "", "pieces": []}
    rows = [cut | {"fact": 1}, BASE | {"fact": 2}, BASE | {"fact": 3, "prompt": ""}, BASE | {"fact": 4, "prompt": "", "show": False}]
    assert [g["cause"] for g in task.table(rows)] == ["поиск", "генерация", "чанкинг"], "увидели поровну: выше тот, где больше провалов, потом по алфавиту"
