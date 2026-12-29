import pytest
from common.llm import ask


def test_model_sees_its_own_answer(task):
    seen = []
    chat = task.Chat(lambda m: seen.append(list(m)) or f"ответ {len(seen)}", "Правила")
    chat.say("первый")
    chat.say("второй")
    assert [(m["role"], m["content"]) for m in seen[1]] == [
        ("system", "Правила"), ("user", "первый"), ("assistant", "ответ 1"), ("user", "второй")]


def test_failed_call_does_not_break_history(task):
    calls = []

    def flaky(messages):
        calls.append(list(messages))
        if len(calls) == 1:
            raise TimeoutError
        return "ок"

    chat = task.Chat(flaky, "Правила")
    with pytest.raises(TimeoutError):
        chat.say("вопрос")
    chat.say("вопрос")
    assert [m["role"] for m in calls[1]] == ["system", "user"], "После сбоя вопрос не должен задвоиться"


@pytest.mark.model
def test_real_model_remembers(task):
    chat = task.Chat(lambda m: ask(m, temperature=0, max_tokens=60), "Отвечай коротко, на русском.")
    first = chat.say("Придумай одно случайное слово из пяти букв. Ответь только этим словом.")
    second = chat.say("Какое слово ты только что назвал? Ответь только этим словом.")
    clean = lambda s: s.strip(" .!«»\"\n").lower()  # noqa: E731
    assert clean(first) in clean(second), f"Сначала: {first!r}, потом: {second!r}"
