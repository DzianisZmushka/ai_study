import dataclasses

import pytest
from common.llm import load_profile

LOCAL = {"base_url": "http://localhost:11434/v1", "model": "local-model"}
CLOUD = {"base_url": "https://api.example.com/v1", "model": "cloud-model", "api_key_env": "TEST_CLOUD_KEY"}


def test_url_is_used_as_is(task):
    assert task.client_args(LOCAL)["base_url"] == LOCAL["base_url"]


def test_local_profile_needs_no_key(task):
    assert task.client_args(LOCAL)["api_key"], "Клиент не создастся с пустым ключом"


def test_cloud_key_comes_from_environment(task, monkeypatch):
    monkeypatch.setenv("TEST_CLOUD_KEY", "secret")
    assert task.client_args(CLOUD)["api_key"] == "secret"


def test_model_comes_from_profile(task):
    assert task.request_args(LOCAL, "Привет")["model"] == "local-model"
    assert task.request_args(CLOUD, "Привет")["model"] == "cloud-model"


@pytest.mark.model
def test_real_model_answers(task):
    profile = dataclasses.asdict(load_profile("local"))
    answer = task.ask(profile, "Назови столицу Франции одним словом.")
    assert "париж" in answer.lower(), f"Ответ модели: {answer!r}"
