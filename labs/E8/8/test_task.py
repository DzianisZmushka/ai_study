import threading
import time

import pytest

JOB = {"goal": "Найти срок гарантии", "inputs": ["файл warranty.md"], "result": "число месяцев и цитата", "limits": ["не больше 5 вызовов"]}


def job(goal):
    return {**JOB, "goal": goal}


def test_brief(task):
    assert task.brief(JOB) == "Цель: Найти срок гарантии\nДано:\n- файл warranty.md\nВерни: число месяцев и цитата\nОграничения:\n- не больше 5 вызовов"
    assert task.brief({**JOB, "limits": []}).endswith("Верни: число месяцев и цитата")


@pytest.mark.parametrize("field", ["goal", "inputs", "result"])
def test_empty_field(task, field):
    with pytest.raises(ValueError, match=field):
        task.brief({**JOB, field: ""})


def test_everyone_sees_only_own_brief(task):
    seen = []
    task.run_team([job("первое"), job("второе")], lambda text: seen.append(text) or "секрет", workers=1)
    assert seen == [task.brief(job("первое")), task.brief(job("второе"))]


def test_one_mistake_does_not_stop_the_others(task):
    def worker(text):
        if "плохое" in text:
            raise TimeoutError("не успел")
        return "готово"

    r = task.run_team([job("а"), job("плохое"), {"goal": "пустое"}, job("б")], worker)
    assert [x["ok"] for x in r] == [True, False, False, True]
    assert r[1]["error"] == "TimeoutError: не успел" and "ValueError" in r[2]["error"]


def test_parallel_but_limited(task):
    now, most, lock = [0], [0], threading.Lock()

    def worker(text):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.05 if "0" in text else 0.02)
        with lock:
            now[0] -= 1
        return text.splitlines()[0]

    r = task.run_team([job(str(i)) for i in range(6)], worker, workers=2)
    assert most[0] == 2 and [x["result"] for x in r] == [f"Цель: {i}" for i in range(6)]


def test_long_result(task):
    r = task.run_team([job("а")], lambda text: "x" * 1000, limit=10)
    assert r[0]["result"] == "x" * 10 + "… [обрезано]"
