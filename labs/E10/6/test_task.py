import pytest


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


def fuse(task, **params):
    clock = Clock()
    return task.Breaker(**{"failures": 3, "pause": 30, "clock": clock, **params}), clock


def broken(breaker, times=3):
    for _ in range(times):
        assert breaker.allow()
        breaker.failure()


def test_opens_after_failures_in_a_row(task):
    breaker, _ = fuse(task)
    broken(breaker, 2)
    assert breaker.state == "closed"
    broken(breaker, 1)
    assert breaker.state == "open" and not breaker.allow()


def test_rare_failures_do_not_add_up(task):
    breaker, _ = fuse(task)
    for _ in range(10):
        broken(breaker, 2)
        assert breaker.allow(), "Две ошибки среди успехов — не авария"
        breaker.success()
    assert breaker.state == "closed"


def test_one_trial(task):
    breaker, clock = fuse(task)
    broken(breaker)
    clock.now += 30
    assert breaker.state == "half-open"
    assert [breaker.allow() for _ in range(3)] == [True, False, False], "На проверку идёт один запрос, а не толпа"
    assert breaker.state == "half-open"
    breaker.success()
    assert breaker.state == "closed" and breaker.allow()
    broken(breaker, 2)
    assert breaker.state == "closed", "После успеха счёт начинается заново"


def test_failed_trial(task):
    breaker, clock = fuse(task)
    broken(breaker)
    clock.now += 31
    assert breaker.allow()
    clock.now += 5
    breaker.failure()
    clock.now += 29
    assert breaker.state == "open" and not breaker.allow(), "Пауза считается от неудачной проверки"
    clock.now += 1
    assert breaker.allow()


def test_lost_trial(task):
    breaker, clock = fuse(task)
    broken(breaker)
    clock.now += 30
    assert breaker.allow()  # the client left, nobody reports
    clock.now += 29
    assert not breaker.allow()
    clock.now += 1
    assert breaker.allow(), "Пропавшая проверка не должна закрыть дорогу навсегда"


def supplier(result, calls, name):
    def ask(question):
        calls.append(name)
        if isinstance(result, Exception):
            raise result
        return result
    return ask


def test_ladder(task):
    calls = []
    a, _ = fuse(task)
    steps = [task.Step("strong", supplier(task.Temporary("timeout"), calls, "strong"), a),
             task.Step("small", supplier("ответ", calls, "small")), task.Step("human", supplier("ждите", calls, "human"))]
    for _ in range(5):
        assert task.answer("?", steps) == {"text": "ответ", "step": "small", "degraded": True, "passed": ["strong"]}
    assert calls.count("strong") == 3, "После трёх ошибок к упавшему серверу больше не ходят"
    assert "human" not in calls


def test_first_step_is_not_degraded(task):
    steps = [task.Step("strong", supplier("ответ", [], "strong"))]
    assert task.answer("?", steps) == {"text": "ответ", "step": "strong", "degraded": False, "passed": []}


def test_our_own_mistake_is_not_hidden(task):
    calls = []
    a, _ = fuse(task)
    steps = [task.Step("strong", supplier(task.Permanent("401"), calls, "strong"), a),
             task.Step("small", supplier("ответ", calls, "small"))]
    for _ in range(5):
        with pytest.raises(task.Permanent):
            task.answer("?", steps)
    assert calls == ["strong"] * 5 and a.state == "closed"


def test_our_own_mistake_means_the_server_is_alive(task):
    a, _ = fuse(task)
    broken(a, 2)
    with pytest.raises(task.Permanent):
        task.answer("?", [task.Step("strong", supplier(task.Permanent("400"), [], "strong"), a)])
    broken(a, 2)
    assert a.state == "closed", "Сервер ответил 400, значит, он жив: счёт ошибок подряд прерван"


def test_success_is_reported(task):
    a, clock = fuse(task)
    broken(a)
    clock.now += 30
    task.answer("?", [task.Step("strong", supplier("ответ", [], "strong"), a)])
    assert a.state == "closed"


def test_nobody(task):
    with pytest.raises(task.Unavailable):
        task.answer("?", [task.Step("strong", supplier(task.Temporary("503"), [], "strong"))])
