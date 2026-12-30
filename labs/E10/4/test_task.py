import asyncio
import json

import pytest


def tracer(task, step=1.0):
    now = [0.0]

    def clock():
        now[0] += step
        return now[0]

    spans = []
    return task.Tracer(spans.append, clock), spans


def test_nested_spans(task):
    t, spans = tracer(task)
    with t.span("request"):
        with t.span("search", {"k": 4}) as s:
            s.set("found", 3)
        with t.span("chat"):
            pass
    by = {s["name"]: s for s in spans}
    assert [s["name"] for s in spans] == ["search", "chat", "request"]
    assert by["request"]["parent"] is None
    assert by["search"]["parent"] == by["chat"]["parent"] == by["request"]["id"]
    assert len({s["trace"] for s in spans}) == 1 and len({s["id"] for s in spans}) == 3
    assert by["search"]["attributes"] == {"k": 4, "found": 3} and by["search"]["status"] == "ok"
    assert by["search"]["seconds"] == 1


def test_error_is_written_and_goes_on(task):
    t, spans = tracer(task)
    with pytest.raises(TimeoutError):
        with t.span("request"):
            with t.span("chat"):
                raise TimeoutError("Иванов, паспорт 4509 123456")
    assert [s["status"] for s in spans] == ["error", "error"], "Упавший шаг важнее всего увидеть в трейсе"
    assert spans[0]["attributes"] == {"error.type": "TimeoutError"}
    assert "Иванов" not in json.dumps(spans, ensure_ascii=False), "Текст ошибки может содержать личное"


@pytest.mark.parametrize("error", [ValueError, asyncio.CancelledError])
def test_any_exception_is_an_error(task, error):
    t, spans = tracer(task)
    with pytest.raises(error):
        with t.span("request"):
            raise error
    assert spans[0]["status"] == "error" and spans[0]["attributes"] == {"error.type": error.__name__}, "Отмена — тоже исход запроса"


def test_after_an_error_the_next_request_is_clean(task):
    t, spans = tracer(task)
    with pytest.raises(ValueError):
        with t.span("request"):
            raise ValueError
    with t.span("request"):
        pass
    assert spans[1]["parent"] is None and spans[0]["trace"] != spans[1]["trace"]


def test_content_is_not_stored(task):
    t, spans = tracer(task)
    with t.span("chat", {"gen_ai.input.messages": "меня зовут Анна", "gen_ai.request.model": "m"}) as s:
        s.set("gen_ai.output.messages", "Анна, добрый день")
    assert spans[0]["attributes"] == {"gen_ai.input.messages.length": 15, "gen_ai.request.model": "m",
                                      "gen_ai.output.messages.length": 17}


def test_two_users_at_the_same_time(task):
    t, spans = tracer(task)

    async def request(user):
        with t.span("request", {"user": user}):
            await asyncio.sleep(0)
            with t.span("chat", {"user": user}):
                await asyncio.sleep(0)

    async def both():
        await asyncio.gather(request("а"), request("б"))

    asyncio.run(both())
    for user in "аб":
        chat, root = [s for s in spans if s["attributes"]["user"] == user]
        assert root["name"] == "request" and root["parent"] is None, "Запрос второго человека попал внутрь первого"
        assert chat["parent"] == root["id"] and chat["trace"] == root["trace"]
    assert len({s["trace"] for s in spans}) == 2


def test_own_time(task):
    spans = [{"id": "1", "parent": None, "name": "request", "seconds": 11},
             {"id": "2", "parent": "1", "name": "search", "seconds": 4},
             {"id": "3", "parent": "2", "name": "vectors", "seconds": 3},
             {"id": "4", "parent": "1", "name": "chat", "seconds": 2}, {"id": "5", "parent": "1", "name": "chat", "seconds": 3}]
    assert list(task.own_time(spans).items()) == [("chat", 5), ("vectors", 3), ("request", 2), ("search", 1)]
