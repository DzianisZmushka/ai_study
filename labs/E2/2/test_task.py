import pytest
from common.llm import call


def allowed(text: str) -> bool:
    return "гарантируем" not in text.lower()


def test_good_answer_is_unchanged(task):
    pieces = ["Зак", "аз в пути", ". Привезём", " 2.5 кг", " завтра!", " Спасибо"]
    assert "".join(task.safe_stream(pieces, allowed)) == "".join(pieces)


def test_first_sentence_does_not_wait_for_the_last(task):
    def source():
        yield "Заказ в пути. "
        yield "Привезём"
        raise AssertionError("Первое предложение готово, но функция всё ещё ждёт")
    assert next(iter(task.safe_stream(source(), allowed))).strip() == "Заказ в пути."


def test_phrase_split_between_pieces(task):
    out = "".join(task.safe_stream(["Заказ в пути. ", "Мы гаран", "тируем", " доставку. ", "Ждите."], allowed))
    assert "гаран" not in out, f"Пользователь увидел: {out!r}"
    assert out.endswith(task.STOPPED)


def test_source_is_not_read_after_stop(task):
    read = []

    def source():
        for piece in ["Гарантируем. ", "Раз. ", "Два. ", "Три. "]:
            read.append(piece)
            yield piece
    list(task.safe_stream(source(), allowed))
    assert len(read) == 1, f"После запрета прочитано ещё {len(read) - 1} кусков"


def test_dot_inside_number(task):
    parts = list(task.safe_stream(["Привезём 2.", "5 кг завтра. ", "Ждите."], allowed))
    assert [p.strip() for p in parts] == ["Привезём 2.5 кг завтра.", "Ждите."]


def test_forbidden_tail_without_dot(task):
    assert "".join(task.safe_stream(["Мы это гарантируем"], allowed)) == task.STOPPED


@pytest.mark.model
def test_real_stream(task):
    chunks = call("Объясни в трёх предложениях, почему снегопад задерживает доставку.", stream=True, max_tokens=150)
    pieces = [c.choices[0].delta.content or "" for c in chunks if c.choices]
    parts = list(task.safe_stream(pieces, allowed))
    assert "".join(parts) == "".join(pieces)
    assert 1 < len(parts) < len(pieces)
