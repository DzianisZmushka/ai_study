import json

import pytest

TICKET = {"id": "d09", "client_id": 1, "text": "Отмените заказ на томаты"}


class Desk:
    def __init__(self, **answers):
        self.answers, self.calls = answers, []

    def __getattr__(self, name):
        def tool(**args):
            self.calls.append((name, args))
            return self.answers.get(name, {"ok": "сделано"})
        return tool


def agent(*calls, answer="Готово, отменили.", stopped="done"):
    """A prepared agent: one call of the model before every tool and one for the answer."""
    def run(messages, tools, call):
        run.messages, run.results = messages, []
        for name, args in calls:
            call(messages)
            run.results.append(tools[name](**args))
        call(messages)
        return {"answer": answer, "messages": messages, "steps": len(calls) + 1, "stopped": stopped}
    return run


CANCEL, HUMAN = ("cancel_order", {"order_id": 1002}), ("to_human", {"reason": "жалоба"})


def go(task, run, desk=None, ask=lambda m: {}, clock=lambda: 0, **more):
    return task.handle(TICKET, desk or Desk(), run, ask, clock, **more)


def test_closed(task):
    run = agent(("my_orders", {}), CANCEL)
    r = go(task, run)
    assert r == {"id": "d09", "outcome": "closed", "reason": "", "answer": "Готово, отменили.", "card": None, "done": [["cancel_order", {"order_id": 1002}]],
                 "steps": 3, "path": ["my_orders", "cancel_order"], "seconds": 0}
    assert [m["role"] for m in run.messages] == ["system", "user"] and run.messages[1]["content"] == TICKET["text"]


def test_refused_action_is_not_done(task):
    r = go(task, agent(CANCEL), Desk(cancel_order={"error": "в пути"}))
    assert r["outcome"] == "closed" and r["done"] == []


def test_model_asks_for_a_person(task):
    desk, run = Desk(), agent(HUMAN, CANCEL)
    r = go(task, run, desk)
    assert (r["outcome"], r["reason"], r["answer"], r["done"]) == ("human", "жалоба", task.HANDED, [])
    assert desk.calls == [] and "error" in run.results[1], "После передачи человеку действия закрыты"


def test_tool_asks_for_a_person(task):
    r = go(task, agent(("refund", {"order_id": 1}), CANCEL), Desk(refund={"human": "больше 3000"}))
    assert (r["outcome"], r["reason"], r["done"], r["card"]) == ("human", "больше 3000", [], ["refund", {"order_id": 1}])


@pytest.mark.parametrize("change, reason", [({"stopped": "steps", "answer": ""}, "остановлен: steps"), ({"answer": "  "}, "пустой ответ"),
                                            ({"answer": None}, "пустой ответ")])
def test_bad_end(task, change, reason):
    r = go(task, agent(CANCEL, **change))
    assert (r["outcome"], r["reason"], r["answer"]) == ("human", reason, task.HANDED) and len(r["done"]) == 1, "Сделанное видно и здесь"


def test_the_first_cause(task):
    r = go(task, agent(("refund", {}), HUMAN, answer="", stopped="steps"), Desk(refund={"human": "больше 3000"}))
    assert r["reason"] == "больше 3000", "Чинить надо первую причину"


def test_model_is_broken(task):
    def ask(messages):
        raise ConnectionError("нет Ollama")

    r = go(task, agent(CANCEL), ask=ask)
    assert (r["outcome"], r["reason"], r["steps"]) == ("human", "сбой: ConnectionError", 0)


def test_time_is_over(task):
    now, asked = [0], []

    def ask(messages):
        asked.append(1)
        now[0] += 70

    r = go(task, agent(("my_orders", {}), ("my_orders", {}), CANCEL), ask=ask, clock=lambda: now[0], seconds=100)
    assert (r["reason"], len(asked), r["steps"], r["done"]) == ("время вышло", 2, 2, []) and r["seconds"] == 140


TICKETS = [{"id": f"d{i}"} for i in range(6)]


class Work:
    def __init__(self, failing=(), stop=None):
        self.seen, self.failing, self.stop = [], failing, stop

    def __call__(self, ticket):
        if ticket["id"] == self.stop:
            raise KeyboardInterrupt
        self.seen.append(ticket["id"])
        bad = ticket["id"] in self.failing
        human = bad or ticket["id"] == "d0"
        return {"id": ticket["id"], "outcome": "human" if human else "closed", "reason": "сбой: OSError" if bad else "жалоба" * human}


def test_all(task, tmp_path):
    path = tmp_path / "run.jsonl"
    assert task.run_all(path, TICKETS, Work()) == {"status": "finished", "closed": 5, "human": 1}
    again = Work()
    assert task.run_all(path, TICKETS, again) == {"status": "finished", "closed": 5, "human": 1} and again.seen == []
    assert len([json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]) == 6


def test_break_in_the_middle(task, tmp_path):
    path = tmp_path / "run.jsonl"
    with pytest.raises(KeyboardInterrupt):
        task.run_all(path, TICKETS, Work(stop="d3"))
    with path.open("ab") as file:
        file.write('{"id": "d3", "outcome": "clo'.encode())
    work = Work()
    assert task.run_all(path, TICKETS, work)["closed"] == 5 and work.seen == ["d3", "d4", "d5"]
    again = Work()
    task.run_all(path, TICKETS, again)
    assert again.seen == [], "Строка после обрыва испорчена"


def test_failures(task, tmp_path):
    path = tmp_path / "run.jsonl"
    assert task.run_all(path, TICKETS, Work(["d1", "d3"])) == {"status": "finished", "closed": 3, "human": 1}
    work = Work()
    assert task.run_all(path, TICKETS, work)["closed"] == 5 and work.seen == ["d1", "d3"]


def test_failures_are_not_in_a_row(task, tmp_path):
    work = Work(["d0", "d2", "d4"])
    assert task.run_all(tmp_path / "run.jsonl", TICKETS, work)["status"] == "finished" and len(work.seen) == 6


def test_system_is_down(task, tmp_path):
    work = Work([t["id"] for t in TICKETS])
    assert task.run_all(tmp_path / "run.jsonl", TICKETS, work) == {"status": "stopped", "closed": 0, "human": 0} and len(work.seen) == 3
