import pytest


def row(seconds=1.0, ok=True, tokens_in=1000, tokens_out=100):
    return {"ok": ok, "tokens_in": tokens_in, "tokens_out": tokens_out, "seconds": seconds}


def test_input_and_output_have_different_prices(task):
    r = task.report([row(tokens_in=1_000_000, tokens_out=1_000_000)], price_in=1, price_out=4)
    assert r["cost"] == pytest.approx(5)


def test_failed_calls_cost_money(task):
    r = task.report([row(), row(ok=False)], price_in=1, price_out=1)
    assert r["cost"] == pytest.approx(0.0022)
    assert r["cost_per_success"] == pytest.approx(0.0022), "Неудачный вызов тоже оплачен"


def test_slow_tail_is_visible(task):
    r = task.report([row(1.0)] * 18 + [row(20.0)] * 2, 1, 1)
    assert r["p50"] == 1.0, "Обычный клиент ждёт 1 секунду"
    assert r["p95"] == 20.0, "Каждый десятый ждёт 20 секунд, в отчёте этого не видно"


def test_timeouts_count_in_time(task):
    r = task.report([row(1.0)] * 9 + [row(60.0, ok=False)], 1, 1)
    assert r["p95"] == 60.0


def test_nothing_succeeded(task):
    r = task.report([row(ok=False)], 1, 1)
    assert r["cost_per_success"] is None
    assert r["cost"] > 0
