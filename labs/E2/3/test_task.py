import pytest


def run(task, failures, attempts=3):
    """Call with_retry with a function that fails with the given errors, then returns "ok"."""
    queue, calls, sleeps = list(failures), [], []

    def fn():
        calls.append(1)
        if queue:
            raise queue.pop(0)
        return "ok"
    try:
        result = task.with_retry(fn, attempts=attempts, sleep=sleeps.append)
    except Exception as error:
        result = error
    return result, len(calls), sleeps


@pytest.mark.parametrize("status", [None, 408, 429, 500, 503])
def test_temporary_failure_is_retried(task, status):
    result, calls, _ = run(task, [task.ApiError(status)])
    assert (result, calls) == ("ok", 2)


@pytest.mark.parametrize("status", [400, 401, 404])
def test_permanent_failure_is_not_retried(task, status):
    result, calls, _ = run(task, [task.ApiError(status)])
    assert calls == 1, f"Ошибка {status} не пройдёт сама, а запросов было {calls}"
    assert isinstance(result, task.ApiError)


def test_bug_in_own_code_is_not_hidden(task):
    result, calls, _ = run(task, [KeyError("content")])
    assert isinstance(result, KeyError) and calls == 1


def test_last_error_is_raised(task):
    result, calls, sleeps = run(task, [task.ApiError(503)] * 9)
    assert calls == 3
    assert isinstance(result, task.ApiError), f"Все попытки неудачны, а функция вернула {result!r}"
    assert len(sleeps) == 2, "После последней попытки ждать незачем"


def test_delay_grows(task):
    _, _, sleeps = run(task, [task.ApiError(500)] * 3, attempts=4)
    assert len(sleeps) == 3
    for delay, full in zip(sleeps, (1, 2, 4)):
        assert 0.75 * full <= delay <= full, f"Паузы: {sleeps}"


def test_delay_is_random(task):
    assert len({run(task, [task.ApiError(500)])[2][0] for _ in range(20)}) > 1, "Все клиенты вернутся одновременно"


def test_server_asks_to_wait(task):
    assert run(task, [task.ApiError(429, retry_after=7)])[2][0] >= 7
