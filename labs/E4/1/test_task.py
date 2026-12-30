import json

import pytest

FIELDS = ["supplier", "number", "date", "total", "vat"]


def kinds(field: dict) -> set[str]:
    """Allowed types, written in any of the usual ways."""
    if "anyOf" in field:
        return set().union(*(kinds(option) for option in field["anyOf"]))
    kind = field["type"]
    return set(kind) if isinstance(kind, list) else {kind}


def test_all_fields_are_required(task):
    schema = task.schema()
    assert sorted(schema["properties"]) == sorted(schema["required"]) == sorted(FIELDS)


def test_extra_fields_are_forbidden(task):
    assert task.schema().get("additionalProperties") is False


def test_types(task):
    types = {name: kinds(field) for name, field in task.schema()["properties"].items()}
    assert types == {"supplier": {"string"}, "number": {"string", "null"}, "date": {"string"},
                     "total": {"number"}, "vat": {"number", "null"}}


def test_good_answer(task):
    assert task.read('{"supplier": "ООО «Луч»", "vat": null}', "stop") == {"supplier": "ООО «Луч»", "vat": None}


@pytest.mark.parametrize("content, reason", [
    ('{"supplier": "ООО «Луч»", "total": 114', "length"),
    ('{"supplier": "ООО «Луч»"}', "length"),
    ('{"supplier": "ООО «Луч»", "total": 114', "stop"),
    ("Не могу разобрать счёт", "stop"),
    ('["ООО «Луч»"]', "stop"),
])
def test_bad_answer_is_refused(task, content, reason):
    with pytest.raises(ValueError) as error:
        task.read(content, reason)
    assert not isinstance(error.value, json.JSONDecodeError), "Нужен понятный текст, а не ошибка разбора"


@pytest.mark.model
def test_real_model(task):
    from common.llm import call
    response = call(
        [{"role": "system", "content": "Извлеки данные из счёта. Если НДС нет, vat — null. Дата в виде ГГГГ-ММ-ДД."},
         {"role": "user", "content": "ИП Ковалёв А.П., сч. 44/К от 7 апреля 2025г. Итого 13500 руб. НДС не облагается."}],
        temperature=0, max_tokens=200,
        response_format={"type": "json_schema",
                         "json_schema": {"name": "invoice", "strict": True, "schema": task.schema()}})
    data = task.read(response.choices[0].message.content, response.choices[0].finish_reason)
    assert sorted(data) == sorted(FIELDS) and data["total"] == 13500
