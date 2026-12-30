CASES = [{"id": 1, "text": "два"}, {"id": 2, "text": "сбой"}, {"id": 3, "text": "три"}]


def equal(case, answer):
    return answer == case["text"].upper()


def shout(text):
    if text == "сбой":
        raise TimeoutError("server is silent")
    return text.upper()


def ticks():
    now = iter(range(1000))
    return lambda: next(now)


def test_one_failure_does_not_stop_the_run(task):
    rows = task.run(CASES, shout, equal, "v1", {}, ticks())["rows"]
    assert [r["right"] for r in rows] == [True, False, True]
    assert rows[1] == {"id": 2, "right": False, "answer": None, "error": "TimeoutError: server is silent", "seconds": None}


def test_error_in_the_check(task):
    rows = task.run(CASES[:1], shout, lambda case, answer: case["label"] == answer, "v1", {}, ticks())["rows"]
    assert rows[0]["answer"] == "ДВА" and rows[0]["error"].startswith("KeyError") and rows[0]["right"] is False


def test_saved_answers(task):
    calls, saved = [], {}

    def answer(text):
        calls.append(text)
        return shout(text)

    task.run(CASES, answer, equal, "v1", saved, ticks())
    second = task.run(CASES, answer, equal, "v1", saved, ticks())
    assert calls == ["два", "сбой", "три", "сбой"], "Сбой не сохраняется, готовое не спрашивается снова"
    assert [r["seconds"] for r in second["rows"]] == [None, None, None]
    task.run(CASES[:1], answer, equal, "v2", saved, ticks())
    assert calls[-1] == "два", "Другая версия — другие ответы"


def test_empty_answer_is_saved_too(task):
    calls = []
    saved = {}
    for _ in range(2):
        task.run(CASES[:1], lambda text: calls.append(text) or "", equal, "v1", saved, ticks())
    assert len(calls) == 1


def test_golden_hash(task):
    a = task.golden_hash([{"id": 1, "text": "а"}, {"id": 2, "text": "б"}])
    assert a == task.golden_hash([{"text": "б", "id": 2}, {"text": "а", "id": 1}]) and len(a) == 8
    assert a != task.golden_hash([{"id": 1, "text": "а"}, {"id": 2, "text": "в"}])


def test_history(task, tmp_path):
    path = tmp_path / "history.jsonl"
    assert task.history(path) == []
    for name in ("первая", "вторая"):
        task.add(path, task.run(CASES, shout, equal, name, {}, ticks()))
    assert [r["name"] for r in task.history(path)] == ["первая", "вторая"]


def test_summary(task):
    result = {"rows": [{"right": True, "error": None, "seconds": 2}, {"right": False, "error": None, "seconds": None},
                       {"right": False, "error": "TimeoutError: x", "seconds": None}, {"right": True, "error": None, "seconds": 4}]}
    assert task.summary(result) == {"right": 2, "wrong": 1, "errors": 1, "seconds": 3}
    assert task.summary({"rows": [{"right": True, "error": None, "seconds": None}]})["seconds"] is None
