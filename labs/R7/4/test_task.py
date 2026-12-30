import json
import math

import pytest

GRAMMAR = [("text", '{"topic": "'), ("one of", ["связь", "связь и тв", "оплата"]), ("text", '", "days": '), ("digits", 1, 2), ("text", "}")]
VOCAB = ['{"', "topic", '": "', "связь", " и тв", "опл", "ата", '", "', "days", '": ', "1", "14", "7", "7}", "}", '"', "связка", "", "<end>"]


def at(task, text):
    states = task.start(GRAMMAR)
    for char in text:
        states = task.step(GRAMMAR, states, char)
        assert states, text
    return states


def names(task, text):
    return {token for token, ok in zip(VOCAB, task.mask(GRAMMAR, at(task, text), VOCAB)) if ok}


def test_every_character_is_checked(task):
    assert names(task, '{"topic": "') == {"связь", "опл"}, "«связка» начинается правильно, а кончается нет"


def test_token_crosses_the_border(task):
    assert names(task, '{"topic": "связь", "days": ') == {"1", "14", "7", "7}"}


def test_option_may_go_on(task):
    assert names(task, '{"topic": "связь') == {" и тв", '", "', '"'}


def test_end_only_when_complete(task):
    assert names(task, '{"topic": "оплата", "days": 14') == {"}"}, "Ни END, ни третья цифра здесь невозможны"
    assert names(task, '{"topic": "оплата", "days": 14}') == {"<end>"}


def test_choose_the_best_allowed(task):
    logits = [5.0, 1.0, 3.0, 2.0]
    index, share = task.choose(logits, [False, True, True, True])
    assert index == 2, "Взят не лучший из разрешённых"
    truth = [math.exp(x) for x in logits]
    assert share == pytest.approx(sum(truth[1:]) / sum(truth))
    assert task.choose([1000.0, 999.0], [False, True])[1] == pytest.approx(0.2689, abs=1e-3), "exp от больших чисел переполняется"
    with pytest.raises(ValueError):
        task.choose(logits, [False] * 4)


def test_generate(task):
    wish = '{"topic": "связка", "days": 7}'

    def model(text):  # wants to write its own text and gives the last place to nonsense
        return [4.0 if token and wish.startswith(text + token) else 2.0 if token == "связь" else 1.0 if token == "7}" else 0.5 if token == '", "'
                else 0.0 for token in VOCAB]

    text, shares = task.generate(model, GRAMMAR, VOCAB)
    assert json.loads(text) == {"topic": "связь", "days": 7}
    assert len(shares) >= 7 and all(0 < s <= 1 for s in shares)
    text, shares = task.generate(lambda _: [0.0] * len(VOCAB), [("text", "1")], VOCAB)
    assert text == "1" and len(shares) == 2, "Доля конца тоже входит в список"
    with pytest.raises(ValueError):
        task.generate(model, GRAMMAR, VOCAB, limit=3)
