def run(answers, golden="g1", seconds=1.0):
    return {"golden": golden, "prompt": "v", "model": "m", "answers": answers, "seconds": seconds}


OLD = run({1: True, 2: True, 3: False, 4: True})


def test_baseline(task):
    history = [run({1: True}), run({2: True}), run({3: True}, golden="g2")]
    assert task.baseline(history, "g1") is history[1]
    assert task.baseline(history, "g3") is None and task.baseline([], "g1") is None


def test_rejected_version_is_not_a_baseline(task):
    history = [run({1: True}), run({2: True}) | {"accepted": False}]
    assert task.baseline(history, "g1") is history[0]


def test_good_version(task):
    assert task.gate(OLD, run({1: True, 2: True, 3: True, 4: True}, seconds=1.3), critical={1}) == []


def test_high_accuracy_is_not_enough(task):
    old, new = run({i: True for i in range(10)}), run({i: i != 7 for i in range(10)})
    assert task.gate(old, new, critical=set()) == ["сломано 1, исправлено 0"]
    assert task.gate(old, new, critical=set(), lose=1) == []
    assert task.gate(old, new, critical={7}, lose=1) == ["сломан критичный пример: 7"]


def test_all_reasons_in_order(task):
    assert task.gate(OLD, run({1: False, 2: False}, seconds=2.0), critical={2}) == [
        "потеряны примеры: 3, 4", "сломан критичный пример: 2", "сломано 2, исправлено 0", "медленнее в 2.0 раза"]


def test_other_examples(task):
    assert task.gate(OLD, run({1: False}, golden="g2"), critical={1}) == ["другие примеры: сравнивать нельзя"]
