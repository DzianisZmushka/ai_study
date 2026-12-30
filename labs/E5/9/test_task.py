import pytest


def s(shown=True, rating=None, edited=0.0, sent=True, asked=False):
    return {"user": "u", "shown": shown, "rating": rating, "edited": edited, "sent": sent, "asked_human": asked}


def test_silent_users_count(task):
    r = task.online([s(rating=1), s(rating=1), s(rating=-1)] + [s()] * 7)
    assert r["likes"] == pytest.approx(2 / 3) and r["rated"] == 0.3 and r["likes_low"] == 0.2


def test_rewritten_answer_is_not_accepted(task):
    r = task.online([s(edited=0.1), s(edited=0.8), s(sent=False), s()])
    assert r["accepted"] == 0.5


def test_only_shown(task):
    r = task.online([s(asked=True), s(), s(shown=False, asked=True, sent=False)])
    assert r["escalated"] == 0.5 and r["accepted"] == 1 and r["likes"] is None
    with pytest.raises(ValueError):
        task.online([s(shown=False)])


def test_groups(task):
    users = [f"user{i}" for i in range(1000)]
    first = [task.group(u, "greeting") for u in users]
    assert first == [task.group(u, "greeting") for u in users], "Пользователь не должен прыгать между группами"
    assert 430 < first.count("A") < 570
    same = sum(a == task.group(u, "price") for a, u in zip(first, users))
    assert 430 < same < 570, "В другом тесте деление должно быть другим"
