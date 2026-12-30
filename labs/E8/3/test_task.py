import json

START = [{"role": "system", "content": "s"}, {"role": "user", "content": "Где заказ 1040?"}]


def use(*calls):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": arguments}} for i, (name, arguments) in enumerate(calls)]}


class Model:
    """Gives the prepared messages one by one, the last one repeats. Stops a loop that does not end."""

    def __init__(self, *plan):
        self.plan, self.seen = plan, []

    def __call__(self, messages):
        self.seen.append([dict(m) for m in messages])
        assert len(self.seen) < 50, "Агент не остановился"
        return dict(self.plan[min(len(self.seen), len(self.plan)) - 1])


DONE = {"role": "assistant", "content": "Доставлен"}
TOOLS = {"get_order": lambda order_id: {"order_id": order_id, "status": "доставлен"}, "days": lambda: ["05"]}


def test_answer_without_tools(task):
    r = task.run_agent(START, TOOLS, Model(DONE))
    assert (r["answer"], r["steps"], r["stopped"]) == ("Доставлен", 1, "done")
    assert len(START) == 2 and r["messages"] == [*START, DONE], "Исходный список менять нельзя"


def test_all_calls_get_results(task):
    model = Model(use(("get_order", '{"order_id": 1040}'), ("days", "{}")), DONE)
    r = task.run_agent(START, TOOLS, model)
    second = model.seen[1]
    assert second[2]["tool_calls"], "Модель должна видеть собственную просьбу"
    assert [m["tool_call_id"] for m in second[3:]] == ["c0", "c1"]
    assert json.loads(second[3]["content"]) == {"order_id": 1040, "status": "доставлен"} and "доставлен" in second[3]["content"]
    assert r["steps"] == 2


def test_errors_go_to_the_model(task):
    def broken(order_id):
        raise ConnectionError("база недоступна")

    calls = [("get_ordr", "{}"), ("get_order", '{"id": 5}'), ("get_order", "{не json"), ("get_order", "[1]"), ("broken", '{"order_id": 1}')]
    model = Model(use(*calls), DONE)
    r = task.run_agent(START, {**TOOLS, "broken": broken}, model)
    errors = [json.loads(m["content"])["error"] for m in model.seen[1][3:]]
    assert len(errors) == 5 and r["stopped"] == "done"
    assert "get_order" in errors[0] and "days" in errors[0]
    assert "TypeError" in errors[1] and "ConnectionError" in errors[4] and "база недоступна" in errors[4]


def test_limit_of_steps(task):
    model = Model(*[use(("get_order", f'{{"order_id": {i}}}')) for i in range(60)])
    r = task.run_agent(START, TOOLS, model, max_steps=4)
    assert (r["stopped"], r["steps"], r["answer"], len(model.seen)) == ("steps", 4, "", 4)


def test_the_same_call_again_and_again(task):
    done = []
    tools = {"days": lambda a=0, b=0: done.append(1)}
    model = Model(use(("days", '{"a": 1, "b": 2}')), use(("days", '{"b":2,"a":1}')), use(("days", '{"a": 1, "b": 2}')))
    r = task.run_agent(START, tools, model)
    assert r["stopped"] == "loop" and len(done) == 2
