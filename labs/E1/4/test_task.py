import random

import pytest
from common.llm import ask


def fake_ask(prompt, temperature, seed):
    if temperature == 0:
        return "Барсик"
    return random.Random(seed).choice([f"Имя{i}" for i in range(1000)])


def test_zero_temperature_has_one_answer(task):
    assert task.variety(fake_ask, "?", [0], repeats=8) == {0: 1 / 8}


def test_high_temperature_gives_different_answers(task):
    assert task.variety(fake_ask, "?", [1.0], repeats=8)[1.0] > 0.5


def test_experiment_is_reproducible(task):
    assert task.variety(fake_ask, "?", [0, 1.0]) == task.variety(fake_ask, "?", [0, 1.0])


@pytest.mark.model
def test_real_model(task):
    report = task.variety(lambda p, **k: ask(p, max_tokens=12, **k),
                          "Придумай имя для кота. Ответь одним словом.", [0, 1.5], repeats=6)
    print(report)
    assert report[1.5] > report[0]
