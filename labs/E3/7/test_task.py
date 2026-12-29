import pytest

PARTS = {"role": "Ты диспетчер.", "rules": "ПРАВИЛА", "bad_example": "ВРЕДНЫЙ ПРИМЕР", "format": "ФОРМАТ"}
CASES = [{"text": "a", "label": "СТОП"}, {"text": "b", "label": "ЗАМЕТКА"},
         {"text": "c", "label": "СТОП"}, {"text": "d", "label": "ЗАМЕТКА"}]


def fake(system, text):
    """Knows "a" always; "b" needs rules; the bad example spoils "c" and "d"; no format — a long answer."""
    right = {"a": "СТОП", "b": "ЗАМЕТКА", "c": "СТОП", "d": "ЗАМЕТКА"}[text]
    if text == "b" and "ПРАВИЛА" not in system or text in "cd" and "ВРЕДНЫЙ" in system:
        right = "РЕМОНТ"
    return right + "\n" if "ФОРМАТ" in system else f"Думаю, это {right}, потому что..."


def test_accuracy_is_strict(task):
    assert task.accuracy(PARTS, CASES, fake) == 0.5
    no_format = {k: v for k, v in PARTS.items() if k != "format"}
    assert task.accuracy(no_format, CASES, fake) == 0, "«Думаю, это СТОП» программа не поймёт"


def test_one_part_at_a_time_on_all_cases(task):
    assert task.ablate(dict(PARTS), CASES, fake) == pytest.approx(
        {"role": 0, "rules": -0.25, "bad_example": 0.5, "format": -0.5})


def test_prompt_is_not_damaged(task):
    parts = dict(PARTS)
    task.ablate(parts, CASES, fake)
    assert parts == PARTS, "После проверки от промпта ничего не осталось"
