import pytest

HISTORY = [{"role": "user", "content": f"сообщение {i}"} for i in range(5)] + [
    {"role": "user", "content": "какая гарантия на Nero 400"}, {"role": "assistant", "content": "24 месяца"}]


def never(prompt):
    raise AssertionError("модель звать не нужно")


@pytest.mark.parametrize("question, answer", [
    ("А для Verde?", True), ("Сколько стоит доставка второй машины в Казань", False),
    ("Что делать, если его уронили при переезде?", True), ("Как часто нужно чистить машину от накипи", False)])
def test_needs_history(task, question, answer):
    assert task.needs_history(question, HISTORY) is answer
    assert task.needs_history(question, []) is False


def test_rewrite(task):
    prompts = []
    r = task.rewrite("А для Verde?", HISTORY, lambda p: prompts.append(p) or "\n«Какая гарантия на Verde Pro?»\nпояснение")
    assert r == "Какая гарантия на Verde Pro?"
    assert "24 месяца" in prompts[0] and "А для Verde?" in prompts[0]
    assert "сообщение 3" in prompts[0] and "сообщение 2" not in prompts[0]


def test_clear_question_is_not_touched(task):
    question = "Как часто нужно чистить машину от накипи"
    assert task.rewrite(question, HISTORY, never) == question


@pytest.mark.parametrize("bad", ["", "  \n", "x" * 201])
def test_bad_answer(task, bad):
    assert task.rewrite("А для Verde?", HISTORY, lambda p: bad) == "А для Verde?"


def test_the_model_is_down(task):
    def broken(prompt):
        raise ConnectionError

    assert task.rewrite("А для Verde?", HISTORY, broken) == "А для Verde?"
    assert task.variants("лужа", broken) == ["лужа"]


def test_variants(task):
    text = "1. Течёт вода\n\n2) Протечка поддона\n- ЛУЖА\n3. течёт вода\n4. Утечка\n5. Лишний"
    assert task.variants("лужа", lambda p: text, n=3) == ["лужа", "Течёт вода", "Протечка поддона", "Утечка"]
    assert task.variants("400 чашек", lambda p: "2,5 чашки", n=3) == ["400 чашек", "2,5 чашки"]
