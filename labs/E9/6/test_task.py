import json

import pytest

KEY = b"secret"
EVENT = {"trace": "t1", "who": "agent", "tool": "refund", "order_id": 1044, "amount": 5800, "decision": "ask", "approved_by": "anna",
         "client_id": 103, "comment": "Паспорт 4508 123456", "phone": "+7 900 777-88-99"}


@pytest.fixture
def journal(task, tmp_path):
    path = tmp_path / "audit.jsonl"
    audit = task.Audit(path, KEY, lambda: 100.0)
    for n in range(5):
        audit.write({**EVENT, "amount": n})
    return path, audit


def edit(path, change):
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text("\n".join(change(lines)) + "\n", encoding="utf-8")


def test_nothing_personal(task, journal):
    path, _ = journal
    record = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert record["hidden"] == ["comment", "phone"] and "client_id" not in record
    assert len(record["client"]) == 16 and (record["order_id"], record["approved_by"], record["prev"]) == (1044, "anna", "")
    assert "4508" not in path.read_text(encoding="utf-8")


def test_client_is_the_same_but_cannot_be_guessed(task, tmp_path):
    a = task.Audit(tmp_path / "a", KEY, lambda: 1.0)
    b = task.Audit(tmp_path / "b", b"other", lambda: 1.0)
    assert a.write({"client_id": 103})["client"] == a.write({"client_id": 103})["client"] != b.write({"client_id": 103})["client"]


def test_nested_value_is_hidden(task, tmp_path):
    assert task.Audit(tmp_path / "a", KEY, lambda: 1.0).write({"outcome": {"phone": "+7"}})["hidden"] == ["outcome"]


def test_reserved_fields(task, journal):
    path, audit = journal
    before = path.read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        audit.write({"tool": "refund", "n": 77})
    assert path.read_text(encoding="utf-8") == before


def test_strange_line_break_inside_a_value(task, tmp_path):
    path = tmp_path / "a"
    task.Audit(path, KEY, lambda: 1.0).write({"tool": "refund\u2028x"})
    assert task.Audit(path, KEY, lambda: 2.0).write({"tool": "refund"})["n"] == 2
    assert task.verify(path, KEY) is None


def test_hidden_is_always_there(task, tmp_path):
    assert task.Audit(tmp_path / "a", KEY, lambda: 1.0).write({"tool": "refund"})["hidden"] == []


def test_good_journal(task, journal):
    path, audit = journal
    assert task.verify(path, KEY) is None and task.verify(path, KEY, audit.head()) is None and audit.head()[0] == 5


def test_goes_on_after_a_restart(task, journal):
    path, old = journal
    head = old.head()
    assert task.Audit(path, KEY, lambda: 200.0).write(EVENT)["n"] == 6
    assert task.verify(path, KEY, head) is None


@pytest.mark.parametrize("change, wrong", [
    (lambda x: [*x[:2], x[2].replace('"amount": 2', '"amount": 9'), *x[3:]], 3),
    (lambda x: [*x[:2], *x[3:]], 3), (lambda x: x[1:], 1), (lambda x: [x[0], x[2], x[1], *x[3:]], 2),
    (lambda x: [*x, x[-1]], 6), (lambda x: [*x[:3], "не JSON", *x[3:]], 4), (lambda x: [*x, "[]"], 6)])
def test_tampering(task, journal, change, wrong):
    path, _ = journal
    edit(path, change)
    assert task.verify(path, KEY) == wrong


def test_cut_tail_is_seen_only_with_head(task, journal):
    path, audit = journal
    edit(path, lambda x: x[:3])
    assert task.verify(path, KEY) is None
    assert task.verify(path, KEY, audit.head()) == 4


def test_rewritten_without_the_key(task, journal):
    path, _ = journal
    other = task.Audit(path.with_name("fake"), b"guess", lambda: 100.0)
    for n in range(5):
        other.write({**EVENT, "amount": 1})
    assert task.verify(path.with_name("fake"), KEY) == 1


def test_other_history_under_the_same_key(task, journal):
    path, audit = journal
    other = task.Audit(path.with_name("fake"), KEY, lambda: 100.0)
    for n in range(5):
        other.write({**EVENT, "amount": 1})
    assert task.verify(path.with_name("fake"), KEY, audit.head()) == 5
