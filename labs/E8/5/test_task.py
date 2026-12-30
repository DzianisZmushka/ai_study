import copy

import pytest


def ask(i):
    return {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{i}", "type": "function", "function": {"name": "t", "arguments": "{}"}}]}


def tool(i, text="x" * 50):
    return {"role": "tool", "tool_call_id": f"c{i}", "content": text}


SYSTEM, TASK = {"role": "system", "content": "правила"}, {"role": "user", "content": "задача"}
LONG = [SYSTEM, TASK, ask(1), tool(1), ask(2), tool(2), ask(3), tool(3), ask(4), tool(4)]


def never(messages):
    raise AssertionError("сжимать не нужно")


def test_short_conversation(task):
    r = task.compact(LONG, 10 ** 6, never)
    assert r == LONG and r is not LONG


def test_compact(task):
    before, got = copy.deepcopy(LONG), []
    r = task.compact(LONG, 300, lambda middle: got.extend(middle) or "нашёл клиента", keep=4)
    assert r == [SYSTEM, TASK, {"role": "user", "content": "Заметки о сделанном:\nнашёл клиента"}, *LONG[6:]]
    assert got == LONG[2:6] and LONG == before


@pytest.mark.parametrize("keep, first", [(3, 6), (1, 8)])
def test_answer_of_a_tool_is_not_left_alone(task, keep, first):
    r = task.compact(LONG, 300, lambda middle: "з", keep=keep)
    assert r[3:] == LONG[first:], "Ответ инструмента должен идти вместе с просьбой о нём"


def test_two_answers_of_one_message(task):
    two = ask(5)
    two["tool_calls"].append({**two["tool_calls"][0], "id": "c6"})
    messages = [SYSTEM, TASK, ask(1), tool(1), two, tool(5), tool(6)]
    assert task.compact(messages, 100, lambda middle: "з", keep=1)[3:] == messages[4:]


def test_nothing_in_the_middle(task):
    messages = [SYSTEM, TASK, ask(1), tool(1)]
    assert task.compact(messages, 10, never, keep=4) == messages


def test_shorten(task):
    messages = [{"role": "user", "content": "у" * 30}, ask(1), tool(1, "т" * 30), tool(2, "ок")]
    before = copy.deepcopy(messages)
    r = task.shorten(messages, 10)
    assert r[2]["content"] == "т" * 10 + "… [обрезано, было 30 знаков]"
    assert [r[0], r[1], r[3]] == [before[0], before[1], before[3]] and messages == before
