def row(evidence="за 30 дней", found=("Предупредив за\n30 дней.",), right=True):
    return {"question": "q", "kind": "k", "evidence": evidence, "found": list(found), "right": right}


MISS = {"found": ["Другое"]}


def test_retrieved(task):
    assert task.retrieved(row()) is True
    assert task.retrieved(row(**MISS)) is False
    assert task.retrieved(row(found=["за 30", "дней"])) is False, "Половины в разных кусках — не ответ"
    assert task.retrieved(row(None)) is None


def test_two_halves(task):
    rows = [row()] * 3 + [row(right=False)] + [row(**MISS, right=False)] * 3 + [row(**MISS)] + [row(None), row(None, right=False)]
    assert task.report(rows) == {"right": 0.5, "recall": 0.5, "generation": 0.75, "lucky": 1, "refusal": 0.5, "fix": "поиск"}


def test_generation_is_worse(task):
    r = task.report([row(right=False), row()])
    assert r["fix"] == "генерация" and r["refusal"] is None and r["recall"] == 1


def test_empty_groups(task):
    r = task.report([row(None)])
    assert r == {"right": 1, "recall": None, "generation": None, "lucky": 0, "refusal": 1, "fix": "поровну"}
