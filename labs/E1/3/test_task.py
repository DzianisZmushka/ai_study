import math

import pytest
from common.llm import call


def test_logprob_becomes_percent(task):
    assert task.top_tokens([("да", math.log(0.25))]) == [("да", 25.0)]


def test_most_probable_first(task):
    tokens = [("нет", math.log(0.1)), ("да", math.log(0.7))]
    assert [t for t, _ in task.top_tokens(tokens)] == ["да", "нет"]


def test_answer_probability_is_a_product(task):
    # 0.5 * 0.5 * 0.5 = 0.125
    assert task.answer_probability([math.log(0.5)] * 3) == 12.5


@pytest.mark.model
def test_real_probabilities_are_valid(task):
    response = call("Назови столицу Франции одним словом.", temperature=0, max_tokens=1, logprobs=True, top_logprobs=5)
    first = response.choices[0].logprobs.content[0]
    top = task.top_tokens([(t.token, t.logprob) for t in first.top_logprobs])
    assert 0 < sum(p for _, p in top) <= 100.5
    assert top[0][1] > 30, f"Лидер подозрительно слаб, проверь основание логарифма: {top}"
