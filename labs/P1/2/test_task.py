import re
from collections import Counter
from datetime import date

import pytest


@pytest.fixture
def docs(task):
    return [task.make(seed) for seed in range(400)]


def test_same_seed_same_document(task):
    assert [task.make(s) for s in range(20)] == [task.make(s) for s in range(20)]


def test_every_trap_is_there(task, docs):
    counts = Counter(trap for doc in docs for trap in doc["traps"])
    assert set(counts) == set(task.TRAPS)
    assert min(counts.values()) >= 20, counts
    assert {len(doc["traps"]) for doc in docs} == {0, 1, 2, 3}


def test_documents_differ(docs):
    assert len({doc["truth"]["supplier"] for doc in docs}) >= 8
    assert {doc["kind"] for doc in docs} == {"счёт", "накладная"}
    assert len({doc["text"].splitlines()[0].split()[0] for doc in docs}) >= 3, "Все документы начинаются одинаково"
    dates = [re.search(r"\d{4}-\d\d-\d\d|\d\d\.\d\d\.\d{4}|\d{1,2} [а-я]+ \d{4}", doc["text"].splitlines()[0]) for doc in docs]
    assert len({re.sub(r"\d", "0", re.sub("[а-я]+", "месяц", d.group())) for d in dates if d}) >= 3, "Даты записаны в одном виде"


def test_sums(docs):
    for doc in docs:
        t = doc["truth"]
        equal = abs(t["net"] + (t["vat"] or 0) - t["total"]) <= 0.01
        assert equal != ("спор" in doc["traps"]), doc


def test_truth_is_in_the_text(task, docs):
    for doc in docs:
        t = doc["truth"]
        assert t["supplier"] in doc["text"] and task.money(t["total"]) in doc["text"], doc
        assert task.money(t["net"]) in doc["text"], doc
        assert t["number"] is None or t["number"] in doc["text"], doc
        assert t["vat"] is None or task.money(t["vat"]) in doc["text"], doc
        date.fromisoformat(t["date"])


def test_traps_are_real(docs):
    for doc in docs:
        t, text = doc["truth"], doc["text"]
        assert (t["number"] is None) == ("без номера" in doc["traps"])
        assert (t["vat"] is None) == ("без ндс" in doc["traps"])
        if "без номера" in doc["traps"]:
            assert "№" not in text.splitlines()[0]
        if "покупатель выше" in doc["traps"]:
            assert text.index(t["supplier"]) > min(text.index(b) for b in re.findall(r"(?:ООО|АО|ИП) [^\n]+", text))
        assert len(re.findall(r"\bот \d", text)) == (2 if "две даты" in doc["traps"] else 1), doc


def test_typo_is_visible(task, docs):
    for doc in docs:
        labels = [line.split(":")[0].strip() for line in doc["text"].splitlines() if ":" in line]
        assert any(label not in task.LABELS for label in labels) == ("опечатка" in doc["traps"]), doc


def test_no_hints(task, docs):
    for doc in docs:
        assert "truth" not in doc["text"] and not any(trap in doc["text"] for trap in task.TRAPS), doc
