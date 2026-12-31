import pytest

CASES = [{"question": q, "user": "olga", "fact": n} for n, q in enumerate(("цена", "залог", "бак"))]


class Model:
    def __init__(self, bad=(), error=ValueError):
        self.asked, self.bad, self.error = [], bad, error

    def __call__(self, question, user):
        self.asked.append((question, user))
        if question in self.bad:
            raise self.error("сервер молчит")
        return {"answer": f"{question} для {user}"}


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "journal.db"


def test_rows_in_order(task, path):
    rows = task.Journal(path).run("v1", CASES, Model())
    assert rows == [c | {"answer": f"{c['question']} для olga"} for c in CASES]


def test_second_run_does_not_ask(task, path):
    task.Journal(path).run("v1", CASES, Model())
    again = Model()
    assert len(task.Journal(path).run("v1", CASES, again)) == 3
    assert again.asked == []


def test_other_user_gets_his_own_answer(task, path):
    journal = task.Journal(path)
    journal.run("v1", [{"question": "маржа", "user": "viktor"}], Model())
    row = journal.run("v1", [{"question": "маржа", "user": "dima"}], Model())[0]
    assert row["answer"] == "маржа для dima", "новичок получил ответ директора"


def test_new_version_is_asked_again(task, path):
    journal, model = task.Journal(path), Model()
    journal.run("v1", CASES, model)
    journal.run("v2", CASES, model)
    assert len(model.asked) == 6


def test_error_is_not_saved_and_does_not_stop(task, path):
    journal = task.Journal(path)
    rows = journal.run("v1", CASES, Model(bad=["залог"]))
    assert [r.get("error") for r in rows] == [None, "ValueError: сервер молчит", None]
    again = Model()
    assert journal.run("v1", CASES, again)[1]["answer"] == "залог для olga"
    assert again.asked == [("залог", "olga")]


def test_interrupted_run_keeps_the_answers(task, path):
    with pytest.raises(KeyboardInterrupt):
        task.Journal(path).run("v1", CASES, Model(bad=["бак"], error=KeyboardInterrupt))
    other = task.Journal(path)  # a new program opens the same file
    assert [bool(other.get("v1", "olga", c["question"])) for c in CASES] == [True, True, False]


def test_save_replaces(task, path):
    journal = task.Journal(path)
    journal.save("v1", "olga", "цена", {"answer": "1"})
    journal.save("v1", "olga", "цена", {"answer": "2"})
    assert journal.get("v1", "olga", "цена") == {"answer": "2"}
    assert task.Journal(path).get("v1", "olga", "цена") == {"answer": "2"}, "save вернулся, а на диске записи нет"
    assert journal.get("v1", "olga", "нет такого") is None
