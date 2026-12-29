import json
from pathlib import Path

import pytest

CASES = [{"text": f"{label}{i}", "label": label} for i in range(4) for label in ("баг", "вопрос", "идея")]
LOG = json.loads((Path(__file__).parents[1] / "shift_log.json").read_text(encoding="utf-8"))


def test_no_example_is_in_the_test(task):
    examples, test = task.split(CASES, 1)
    seen = [e["text"] for e in examples if e in test]
    assert not seen, f"Модель видела ответы заранее: {seen}"
    assert len(examples) + len(test) == len(CASES)


def test_every_label_has_equal_share(task):
    examples, _ = task.split(LOG, 2)
    labels = [e["label"] for e in examples]
    assert {label: labels.count(label) for label in labels} == {"СТОП": 2, "РЕМОНТ": 2, "ЗАМЕТКА": 2}


def test_labels_alternate(task):
    examples, _ = task.split(CASES, 2)
    assert [e["label"] for e in examples] == ["баг", "вопрос", "идея"] * 2


def test_first_cases_are_taken_and_order_is_kept(task):
    examples, test = task.split(CASES, 1)
    assert [e["text"] for e in examples] == ["баг0", "вопрос0", "идея0"]
    assert test == CASES[3:]


def test_rare_label_is_reported(task):
    with pytest.raises(ValueError):
        task.split([*CASES, {"text": "редкость", "label": "жалоба"}], 1)


def test_examples_look_like_a_dialog(task):
    messages = task.to_messages("Правила", CASES[:2], "новое")
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user", "assistant", "user"]
    assert messages[1]["content"] == "баг0" and messages[2]["content"] == "баг"
    assert messages[-1]["content"] == "новое"


@pytest.mark.model
def test_real_model(task):
    from common.llm import ask
    examples, _ = task.split(LOG, 1)
    system = "Определи срочность записи из журнала смены: СТОП, РЕМОНТ или ЗАМЕТКА."
    answer = ask(task.to_messages(system, examples, "в щите искры и дым"), temperature=0, max_tokens=10)
    assert answer.strip() in ("СТОП", "РЕМОНТ", "ЗАМЕТКА"), f"Формат не перенят: {answer!r}"
