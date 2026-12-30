import json

import pytest

ORDER = {"order_id": {"type": "integer", "description": "четыре цифры"}}


def message(*calls):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"call_{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(calls)]}


def test_schema(task):
    function = task.schema("get_order", "Один заказ", ORDER)["function"]
    assert function["parameters"] == {"type": "object", "properties": ORDER, "required": ["order_id"], "additionalProperties": False}
    assert task.schema("a", "b", ORDER, required=[])["function"]["parameters"]["required"] == []


def test_arguments_are_text(task):
    got = []
    r = task.answer_calls(message(("get_order", {"order_id": 1040})), {"get_order": lambda order_id: got.append(order_id) or {"статус": "в пути"}})
    assert got == [1040]
    assert r[0]["tool_calls"] and r[1] == {"role": "tool", "tool_call_id": "call_0", "content": '{"статус": "в пути"}'}


def test_several_calls(task):
    r = task.answer_calls(message(("a", {}), ("b", {"x": 1}), ("a", {})), {"a": lambda: 1, "b": lambda x: [x]})
    assert [(m["tool_call_id"], m["content"]) for m in r[1:]] == [("call_0", "1"), ("call_1", "[1]"), ("call_2", "1")]


def test_plain_answer(task):
    plain = {"role": "assistant", "content": "Здравствуйте"}
    assert task.answer_calls(plain, {}) == [plain]


@pytest.mark.model
def test_the_whole_circle(task):
    from common.llm import call

    tool = task.schema("get_order", "Статус заказа по его номеру", ORDER)
    messages = [{"role": "user", "content": "Какой статус у заказа 1043? Узнай инструментом."}]
    first = call(messages, "main", tools=[tool], temperature=0).choices[0].message
    assert first.tool_calls, f"Модель не попросила инструмент: {first.content}"
    messages += task.answer_calls(first.model_dump(exclude_none=True), {"get_order": lambda order_id: {"order_id": order_id, "status": "ждёт в пункте выдачи"}})
    answer = call(messages, "main", tools=[tool], temperature=0).choices[0].message.content
    assert "выдач" in answer.lower(), answer
