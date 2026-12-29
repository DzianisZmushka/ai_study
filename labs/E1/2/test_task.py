import pytest


def msg(role, words):
    return {"role": role, "content": " ".join(["w"] * words)}


def count(text):
    return len(text.split())


RULES = msg("system", 10)


def test_short_chat_is_not_changed(task):
    chat = [RULES, msg("user", 5), msg("assistant", 5), msg("user", 5)]
    assert task.fit_history(chat, 100, count) == chat


def test_rules_survive(task):
    chat = [RULES] + [msg("user", 20) for _ in range(10)]
    assert task.fit_history(chat, 60, count)[0] == RULES


def test_result_fits_with_rules_included(task):
    chat = [RULES] + [msg("user", 20) for _ in range(10)]
    result = task.fit_history(chat, 60, count)
    assert sum(count(m["content"]) for m in result) <= 60
    assert len(result) == 3, "В 60 токенов помещаются правила (10) и два сообщения по 20"


def test_newest_messages_are_kept_in_order(task):
    chat = [RULES] + [{"role": "user", "content": f"m{i}"} for i in range(5)]
    assert [m["content"] for m in task.fit_history(chat, 12, count)[1:]] == ["m3", "m4"]


def test_too_long_question_is_an_error(task):
    with pytest.raises(ValueError):
        task.fit_history([RULES, msg("user", 500)], 60, count)
