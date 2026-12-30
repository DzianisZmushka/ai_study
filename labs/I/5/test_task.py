import pytest

ANSWERS = {1: "Сначала посчитаю пик: 135 заявлений в час.\nНа одном месте  очередь вырастет.", 2: "Возьму всё сразу."}


def mark(q=1, criterion="number", score=2, quote="135 заявлений в час"):
    return {"q": q, "criterion": criterion, "score": score, "quote": quote}


def test_quote_must_exist(task):
    invented = mark(quote="140 заявлений в час")
    assert task.accept(ANSWERS, [mark(), invented | {"criterion": "fact"}]) == ([mark()], [invented | {"criterion": "fact"}]), \
        "Интервьюер оценил слова, которых ты не говорил"


def test_quote_from_another_answer(task):
    alien = mark(q=2)
    assert task.accept(ANSWERS, [alien]) == ([], [alien])


def test_spaces_and_letters_do_not_matter(task):
    marks = [mark(quote="на одном месте очередь ВЫРАСТЕТ"), mark(q=2, criterion="point", quote="Возьму все сразу"),
             mark(criterion="fact", quote="в час. На одном")]
    assert task.accept(ANSWERS, marks) == (marks, [])


def test_empty_quote_only_with_zero(task):
    zero, praise = mark(criterion="limit", score=0, quote=" "), mark(criterion="check", score=2, quote="")
    half = mark(criterion="fact", score=1, quote="\n")
    assert task.accept(ANSWERS, [zero, praise, half]) == ([zero], [praise, half]), "Балл выше нуля без цитаты не засчитывается"


def test_invented_quote_with_zero(task):
    blame = mark(score=0, quote="слова, которых не было")
    assert task.accept(ANSWERS, [blame]) == ([], [blame]), "Придуманный упрёк — такая же ошибка, как придуманная похвала"


def test_unknown_criterion_question_score(task):
    marks = [mark(criterion="charisma"), mark(q=9), mark(score=3), mark(score=True), mark(score=1.5),
             mark(score="2"), mark(score=2.0)]
    for bad in marks:  # one at a time: together they would be rejected as repeats
        assert task.accept(ANSWERS, [bad]) == ([], [bad]), f"Эту оценку надо отбросить: {bad}"


def test_two_marks_for_one_thing(task):
    first, second, other = mark(score=2), mark(score=0), mark(criterion="point")
    assert task.accept(ANSWERS, [first, other, second]) == ([other], [first, second]), "Две разные оценки одного и того же"


def test_same_mark_twice(task):
    assert task.accept(ANSWERS, [mark(), mark()]) == ([], [mark(), mark()]), "Повтор отбрасывают, даже если оценки совпали"


def test_bad_mark_does_not_spoil_a_good_one(task):
    invented, real = mark(quote="слова, которых не было"), mark()
    assert task.accept(ANSWERS, [invented, real]) == ([real], [invented])


def test_summary_without_marks(task):
    good = [mark(score=2), mark(q=2, score=1), mark(criterion="limit", score=0, quote="")]
    assert task.summary(good) == {"number": (1.5, 2), "limit": (0, 1)}, "Критерий без оценок — это «не проверено», а не ноль"
    assert task.weakest(good) == ["limit", "number"]


def test_weakest_equal(task):
    good = [mark(criterion="fact", score=1), mark(criterion="point", score=1)]
    assert task.weakest(good) == ["point", "fact"]


def test_calibrate(task):
    plants = {"a": True, "b": True, "c": False, "d": False, "e": False}
    found = {"a": True, "b": False, "c": True, "d": False, "e": False, "extra": True}
    assert task.calibrate(plants, found) == {"caught": (1, 2), "false_alarm": (1, 3)}, \
        "Пойманные ошибки и ложные тревоги считают отдельно"


def test_calibrate_lazy_interviewer(task):
    assert task.calibrate({1: True, 2: False}, {1: False, 2: False})["caught"] == (0, 1), "Кто всех хвалит, не поймал ничего"


def test_calibrate_missing(task):
    with pytest.raises(ValueError, match="plant-7"):
        task.calibrate({"plant-7": True}, {})
