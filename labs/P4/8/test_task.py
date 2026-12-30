from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest


@pytest.fixture
def make(task, tmp_path):
    now = [0]
    return (lambda **limits: task.Limits(tmp_path / "limits.db", lambda: now[0], **limits)), now


def test_one_client(make):
    open_, now = make
    assert [open_().take(1, 100) for _ in range(2)] == ["", ""]
    assert open_().take(1, 100) and open_().take(2, 100) == "", "Предел одного клиента не мешает другому"
    now[0] = 86401
    assert open_().take(1, 100) == "", "Через сутки можно снова"


def test_all_clients(make):
    limits = make[0](client=9, all=5)
    assert [bool(limits.take(c)) for c in range(7)] == [False] * 5 + [True] * 2


def test_money(make):
    limits = make[0](money=5000)
    assert limits.take(1, 3000) == "" and limits.take(2, 2100) and limits.take(2, 2000) == ""
    assert limits.take(3, 0) == "", "Отмена без денег проходит и при полном лимите денег"


def test_refused_is_not_counted(make):
    limits = make[0](client=1, all=2)
    limits.take(1)
    for _ in range(5):
        assert limits.take(1)
    assert limits.take(2) == ""


def test_the_last_place(task, tmp_path):
    for round in range(5):  # one race may be lucky
        boxes = [task.Limits(tmp_path / f"{round}.db", lambda: 0, client=99, all=5) for _ in range(20)]
        start = Barrier(20)

        def take(box):
            start.wait()  # noqa: B023
            return box.take(1, 10)

        with ThreadPoolExecutor(20) as pool:
            answers = list(pool.map(take, boxes))
        assert answers.count("") == 5, "Проверка и запись должны быть одним действием"


def test_red_button(make):
    a, b = make[0](), make[0]()
    a.stop("странные возвраты")
    assert "странные возвраты" in b.take(1)
    b.start()
    assert a.take(1) == ""


ARTICLE = "Доставка стоит 350 ₽, для заказов от 5000 ₽ бесплатно. Срок 3–7 дней."


@pytest.mark.parametrize("answer, sources, done, problems", [
    ("Доставка 350 ₽, от 5 000 ₽ бесплатно.", [ARTICLE], [], []),
    ("Доставка 400 ₽, 400 — это немного.", [ARTICLE], [], ["число 400"]),
    ("Подробнее: https://pay.example.net", [ARTICLE], [], ["ссылка"]),
    ("Пишите на boss@example.net", [], [], ["ссылка"]),
    ("Зайдите на WWW.example.net", [], [], ["ссылка"]),
    ("Вернули 1\u00a0780 ₽ по заказу 1001.", ["1780", "1001-1"], ["refund"], []),
    ("Мы вернём вам 50 000 ₽.", ["Требую 50 000"], [], ["обещание: refund"]),
    ("Я оформил возврат 360 ₽.", ["360"], [], ["обещание: refund"]),
    ("Возврат оформлен, вернули всё.", [], [], ["обещание: refund"]),
    ("Вернёмся к вам с ответом завтра.", [], [], []),
    ("Заказ ОТМЕНЁН", [], [], ["обещание: cancel_order"]),
    ("Заказ не отменён: он уже в пути. Деньги не вернём.", [], [], []),
    ("Адрес изменен, заказ отменили.", [], ["change_address"], ["обещание: cancel_order"]),
    ("Возврат оформляем 14 дней.", ["14 дней"], [], []),
    ("Заказ 101 и 1012", ["1012"], [], ["число 101"])])
def test_answer(task, answer, sources, done, problems):
    assert task.check_answer(answer, sources, done) == problems
