import copy

import pytest

REQUEST = {
    "model": "main", "temperature": 0,
    "messages": [{"role": "system", "content": "Клиент: Анна, заказ 4417, статус: в пути."},
                 {"role": "user", "content": "Где мой заказ?"}],
}


class Model:
    """Counts real calls and gives a new answer each time."""
    def __init__(self, finish_reason="stop"):
        self.calls, self.finish_reason = 0, finish_reason

    def __call__(self, request):
        self.calls += 1
        return {"text": f"ответ {self.calls}", "finish_reason": self.finish_reason}


@pytest.fixture
def clock():
    return [1000.0]


@pytest.fixture
def cache(task, tmp_path, clock):
    cache = task.Cache(str(tmp_path / "cache.db"), ttl=60, now=lambda: clock[0])
    yield cache
    cache.db.close()


def test_repeat_is_free(cache):
    model = Model()
    first = cache.ask(REQUEST, model)
    assert cache.ask(dict(reversed(REQUEST.items())), model) == first
    assert model.calls == 1


def test_other_client_gets_own_answer(cache):
    model, other = Model(), copy.deepcopy(REQUEST)
    other["messages"][0]["content"] = "Клиент: Борис, заказ 5120, статус: отменён."
    cache.ask(REQUEST, model)
    assert cache.ask(other, model)["text"] == "ответ 2", "Борис получил ответ про заказ Анны"


@pytest.mark.parametrize("change", [{"model": "strong"}, {"temperature": 1}])
def test_other_settings_are_another_request(cache, change):
    model = Model()
    cache.ask(REQUEST, model)
    cache.ask(REQUEST | change, model)
    assert model.calls == 2


def test_old_answer_is_forgotten(cache, clock):
    model = Model()
    cache.ask(REQUEST, model)
    clock[0] += 61
    assert cache.ask(REQUEST, model)["text"] == "ответ 2"


def test_cut_answer_is_not_saved(cache):
    model = Model(finish_reason="length")
    cache.ask(REQUEST, model)
    cache.ask(REQUEST, model)
    assert model.calls == 2, "Обрезанный ответ сохранён, и теперь его получат все"


def test_survives_restart(task, tmp_path):
    model, path = Model(), str(tmp_path / "shared.db")
    for _ in range(2):
        cache = task.Cache(path, ttl=60)
        cache.ask(REQUEST, model)
        cache.db.close()
    assert model.calls == 1


def test_key_does_not_use_hash(cache, monkeypatch):
    def forbidden(_):
        raise AssertionError("hash() даёт новое число при каждом запуске Python")
    with monkeypatch.context() as patch:  # pytest itself needs hash() after the test
        patch.setattr("builtins.hash", forbidden)
        cache.key(REQUEST)


@pytest.mark.model
def test_real_model(cache):
    from common.llm import call

    def real(request):
        choice = call(**request).choices[0]
        return {"text": choice.message.content, "finish_reason": choice.finish_reason}
    request = REQUEST | {"max_tokens": 60}
    first = cache.ask(request, real)
    assert first["text"] and cache.ask(request, real) == first
