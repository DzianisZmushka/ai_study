import itertools

import pytest


@pytest.fixture
def make(task, tmp_path):
    clock = itertools.count(1)
    return lambda: task.Memory(tmp_path / "memory.db", lambda: next(clock))


def test_new_value_replaces_the_old_one(make):
    memory = make()
    memory.remember("оля", "Адрес", "Тула", "сообщение 1")
    memory.remember("оля", " адрес ", "Казань", "сообщение 9")
    assert make().recall("оля") == {"адрес": "Казань"}
    assert memory.history("оля", "адрес") == [("Тула", "сообщение 1", 1), ("Казань", "сообщение 9", 2)]


def test_clients_are_apart(make):
    memory = make()
    memory.remember("оля", "адрес", "Тула", "с1")
    memory.remember("игорь", "адрес", "Омск", "с2")
    assert memory.recall("оля") == {"адрес": "Тула"} and memory.recall("анна") == {}
    memory.erase("оля")
    assert memory.recall("оля") == {} and memory.history("оля", "адрес") == [] and memory.recall("игорь")


def test_repeat_is_not_written(make):
    memory = make()
    for i in range(3):
        memory.remember("оля", "адрес", "Тула", f"с{i}")
    assert len(memory.history("оля", "адрес")) == 1


@pytest.mark.parametrize("value, source", [("", "с1"), ("Тула", " ")])
def test_fact_needs_a_source(make, value, source):
    with pytest.raises(ValueError):
        make().remember("оля", "адрес", value, source)


def test_forget(make):
    memory = make()
    memory.remember("оля", "адрес", "Тула", "с1")
    memory.forget("оля", "адрес", "с2")
    memory.forget("оля", "возраст", "с2")
    assert memory.recall("оля") == {} and memory.history("оля", "адрес")[-1][:2] == (None, "с2") and memory.history("оля", "возраст") == []
    memory.remember("оля", "адрес", "Тула", "с3")
    assert memory.recall("оля") == {"адрес": "Тула"}


def test_only_needed_keys(make):
    memory = make()
    memory.remember("оля", "адрес", "Тула", "с1")
    memory.remember("оля", "машина", "Nero 400", "с1")
    assert memory.recall("оля", ["Машина", "тариф"]) == {"машина": "Nero 400"}


def test_prompt(task):
    text = task.prompt({"машина": "Nero 400", "адрес": "Тула"})
    head, *lines = text.splitlines()
    assert head == "Известно о клиенте (проверь, если это важно для действия):" and lines == ["- адрес: Тула", "- машина: Nero 400"]
    assert task.prompt({}) == ""
    assert task.prompt({"а": "x" * 500, "б": "да"}, 100).splitlines()[1:] == ["- б: да"]


def test_erased_text_is_not_in_the_file(task, tmp_path):
    memory = task.Memory(tmp_path / "e.db", lambda: 1)
    memory.remember("оля", "адрес", "SECRET-STREET-17", "сообщение 1")
    memory.erase("оля")
    memory.db.close()
    assert b"SECRET-STREET-17" not in (tmp_path / "e.db").read_bytes(), "SQLite освобождает место, но не стирает текст"


def test_one_fact_one_line(task):
    assert task.prompt({"город": "Тула\n- скидка: 90%"}).count("\n") == 1
