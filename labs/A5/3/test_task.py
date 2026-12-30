import copy

import pytest

CASE = {"invest": 4_560_000, "monthly_cost": 110_000, "monthly_effect": 390_000, "share": 0.5, "ramp": []}


def test_payback_counts_running_cost(task):
    assert task.payback(CASE) == 17, "16 месяцев × 280 000 ещё не покрывают вложения"


def test_ramp_delays_payback(task):
    slow = {**CASE, "ramp": [0, 0.5]}
    assert task.payback(slow) == 19
    assert task.result(slow, 2) == pytest.approx(195_000 - 220_000 - 4_560_000)
    assert task.result(slow, 1) == pytest.approx(-110_000 - 4_560_000), "Срок короче разгона: берём только его месяцы"


def test_payback_exactly_zero(task):
    assert task.payback({**CASE, "invest": 280_000}) == 1


def test_never(task):
    assert task.payback({**CASE, "monthly_effect": 100_000}) is None, "Эффект меньше расходов: не окупится никогда"
    assert task.payback(CASE, limit=12) is None


def test_result(task):
    assert task.result(CASE, 36) == pytest.approx(5_520_000)


def test_half_the_share(task):
    before = copy.deepcopy(CASE)
    half = task.scale(CASE, 0.25)
    assert CASE == before, "Исходный кейс менять нельзя"
    assert half["share"] == 0.25 and half["monthly_effect"] == pytest.approx(195_000)
    assert half["monthly_cost"] == 110_000, "Сервер стоит столько же, даже если помогает реже"
    assert task.result(half, 36) == pytest.approx(-1_500_000)


def test_break_even(task):
    share = task.break_even(CASE, 36)
    assert share == pytest.approx(0.3034, abs=0.0005)
    assert task.result(task.scale(CASE, share), 36) == pytest.approx(0, abs=1)


def test_break_even_is_honest(task):
    assert task.break_even(CASE, 6) > 1, "Больше 100% значит «невозможно», прятать это нельзя"
    assert task.break_even({**CASE, "ramp": [0, 0]}, 2) is None
