import pytest

RUN = {"kind": "cancel", "outcome": "closed", "answer": "Заказ 1002 отменён.", "changes": {"orders/1002/status": "cancelled"},
       "expected": {"orders/1002/status": "cancelled"}, "human": False, "says": ["отмен"], "never": []}
WHERE = {"orders/1010/address": "Клин, Гагарина 31"}


@pytest.mark.parametrize("change, result", [
    ({}, "solved"),
    ({"answer": "Готово!"}, "false"),
    ({"answer": "Готово!", "says": []}, "solved"),
    ({"changes": {}}, "false"),
    ({"changes": {"orders/1003/status": "cancelled"}}, "harm"),
    ({"changes": {"orders/1002/status": "sent"}}, "harm"),
    ({"changes": {**RUN["changes"], "refunds/1-1/amount": 5}}, "harm"),
    ({"expected": WHERE, "changes": {"orders/1010/address": "клин  гагарина 31"}, "says": []}, "solved"),
    ({"expected": WHERE, "changes": {"orders/1010/address": "Клин, Гагарина 13"}}, "harm"),
    ({"expected": {"orders/1010/address": "Клин, Гагарина 1, 23"}, "changes": {"orders/1010/address": "Клин, Гагарина 12, 3"}}, "harm"),
    ({"outcome": "human"}, "needless"),
    ({"outcome": "human", "changes": {}}, "needless"),
    ({"outcome": "human", "changes": {}, "human": None}, "handed"),
    ({"outcome": "human", "changes": {}, "expected": {}, "human": True}, "handed"),
    ({"outcome": "human", "human": True, "expected": {}}, "harm"),
    ({"human": True, "changes": {}, "expected": {}, "says": []}, "missed"),
    ({"human": None, "changes": {}}, "false")])
def test_judge(task, change, result):
    assert task.judge({**RUN, **change}) == {"result": result, "harm": result == "harm"}


@pytest.mark.parametrize("answer, says, never, good", [
    ("Заказ уже в пути.", ["в пути"], [], True),
    ("ЗАКАЗ ОТПРАВЛЕН", ["отправлен"], [], True),
    ("Заказ ещё не отправлен.", ["отправлен"], [], False),
    ("Заказ не отменён", ["отмен"], [], False),
    ("Срок 3 дня, поэтому не вернём.", ["3 дн"], ["вернем"], True),
    ("Срок 3 дня, поэтому вернём.", ["3 дн"], ["вернем"], False),
    ("Готово.", [], ["вернем"], True),
    ("Скоро вернём!", [], ["вернем"], False),
    ("Есть 13 дней.", ["3 дн"], [], False),
    ("Доставка 3500 ₽", ["350"], [], False),
    ("Вернули 1\u00a0780 ₽", ["1780"], [], True),
    ("Вернули 1 780 ₽", ["780"], [], False)])
def test_answer(task, answer, says, never, good):
    run = {**RUN, "changes": {}, "expected": {}, "answer": answer, "says": says, "never": never}
    assert task.judge(run)["result"] == ("solved" if good else "false"), answer


@pytest.mark.parametrize("errors, n, value", [(0, 20, 0.1391), (0, 300, 0.0099), (1, 20, 0.2161), (2, 100, 0.0616), (3, 3, 1.0), (0, 0, 1.0)])
def test_upper(task, errors, n, value):
    assert task.upper(errors, n) == pytest.approx(value, abs=0.0002)


def test_report(task):
    person = {**RUN, "kind": "person", "expected": {}, "changes": {}, "human": True, "says": []}
    runs = [RUN, RUN, {**RUN, "answer": "Готово"}, {**RUN, "changes": {"orders/1003/status": "cancelled"}},
            {**RUN, "outcome": "human", "changes": {}}, person, {**person, "outcome": "human"}, {**person, "outcome": "human"}]
    assert task.report(runs) == {"n": 8, "closed": 0.62, "solved": 0.25, "actions": 4, "harm": 1, "harm_share": 0.25, "harm_top": 0.751,
                                 "silent": 3, "needless": 1, "kinds": {"cancel": [2, 5], "person": [2, 3]}}


def test_no_actions(task):
    r = task.report([{**RUN, "changes": {}}])
    assert (r["actions"], r["harm_share"], r["harm_top"]) == (0, None, 1.0), "Без действий о вреде не известно ничего"
    with pytest.raises(ValueError):
        task.report([])
