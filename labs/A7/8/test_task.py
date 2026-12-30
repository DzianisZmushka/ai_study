import copy
import json

import pytest


@pytest.mark.parametrize("text, expected", [
    ("пишите на Ivan.Petrov+1@mail.example.com, жду", "пишите на [EMAIL], жду"),
    ("тел. +7 (701) 555-12-34", "тел. [PHONE]"),
    ("8 701 555 12 34 вечером", "[PHONE] вечером"),
    ("+77015551234", "[PHONE]"),
    ("карта 4111 1111 1111 1111", "карта [CARD]"),
    ("карта 4111111111111111.", "карта [CARD]."),
])
def test_content(task, text, expected):
    assert task.clean({"message": text}) == {"message": expected}


@pytest.mark.parametrize("text", [
    "заказ 4111111111111112",
    "накладная 87015551234999",
    "request 550e8400-e29b-41d4-a716-446655440000",
    "сумма 12 400,50 за 3 шт.",
])
def test_useful_numbers_survive(task, text):
    assert task.clean({"message": text}) == {"message": text}, "Без номеров заказа журнал бесполезен"


def test_keys(task):
    record = {"user": {"Full_Name": "Анна Ким", "id": 17, "passport": 123456789, "token": None}}
    assert task.clean(record) == {"user": {"Full_Name": "[HIDDEN]", "id": 17, "passport": "[HIDDEN]", "token": None}}


def test_depth(task):
    record = {"trace": [{"step": 1, "args": {"to": "a.kim@example.com"}}, ["+7 701 555 12 34"]]}
    assert task.clean(record) == {"trace": [{"step": 1, "args": {"to": "[EMAIL]"}}, ["[PHONE]"]]}


def test_json_inside_a_string(task):
    body = json.dumps({"full_name": "Анна Ким", "city": "Алматы"}, ensure_ascii=False)
    cleaned = task.clean({"request_body": body})["request_body"]
    assert json.loads(cleaned) == {"full_name": "[HIDDEN]", "city": "Алматы"}
    assert "Алматы" in cleaned


def test_input_is_not_changed(task):
    record = {"user": {"token": "abc"}, "message": "a@example.com"}
    before = copy.deepcopy(record)
    task.clean(record)
    assert record == before, "Запись ещё нужна программе: маскировать надо копию"


def test_leaks(task):
    records = [{"message": "ok"}, {"message": "a@example.com"}, {"n": {"token": "x"}}, {"body": '{"a":1}'}]
    assert task.leaks(records) == 2
    assert task.leaks([task.clean(r) for r in records]) == 0
