import pytest
from common.llm import load_profile, make_client

MESSAGES = [
    {"role": "system", "content": "Извлеки из письма номер накладной. Ответь только номером."},
    {"role": "user", "content": "Добрый день! По накладной ТН-4471 от 12.03 недостача 2 коробки. Когда довезёте?"},
]


def test_typo_is_reported(task):
    with pytest.raises(ValueError, match="temprature"):
        task.build_request("m", MESSAGES, temprature=0)


def test_wrong_role_is_reported(task):
    with pytest.raises(ValueError, match="boss"):
        task.build_request("m", [{"role": "boss", "content": "Привет"}])


def test_several_answers_are_refused(task):
    with pytest.raises(ValueError):
        task.build_request("m", MESSAGES, n=2)


def test_zero_temperature_survives(task):
    request = task.build_request("m", MESSAGES, temperature=0)
    assert request.get("temperature") == 0, "temperature=0 потерялась: сервер возьмёт своё значение по умолчанию"


def test_none_is_dropped(task):
    assert "stop" not in task.build_request("m", MESSAGES, stop=None, max_tokens=30)


@pytest.mark.model
def test_real_model(task):
    profile = load_profile("local")
    request = task.build_request(profile.model, MESSAGES, temperature=0, max_tokens=30, **profile.extra)
    choice = make_client(profile).chat.completions.create(**request).choices[0]
    assert choice.finish_reason == "stop"
    assert "4471" in choice.message.content
