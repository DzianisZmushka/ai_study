import pytest

HELLO = [{"role": "user", "content": "Привет"}]


class Fake:
    def __init__(self, name, is_local, result=None):
        self.name, self.is_local, self.result, self.calls = name, is_local, result, 0

    def send(self, messages, **params):
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result or {"content": f"от {self.name}", "finish": "stop", "in": 5, "out": 2}


def test_same_answer_type(task):
    for provider in (Fake("local", True), Fake("cloud", False)):
        answer = task.LLM([provider]).ask(HELLO)
        assert isinstance(answer, task.Answer), f"Наружу просочился сырой ответ: {answer!r}"
        assert (answer.text, answer.provider, answer.tokens_in, answer.tokens_out) == (
            f"от {provider.name}", provider.name, 5, 2)


def test_overloaded_provider_is_replaced(task):
    llm = task.LLM([Fake("cloud", False, task.Temporary("503")), Fake("local", True)])
    assert llm.ask(HELLO).provider == "local"


def test_bad_request_is_not_hidden(task):
    backup = Fake("local", True)
    with pytest.raises(task.Permanent):
        task.LLM([Fake("cloud", False, task.Permanent("401")), backup]).ask(HELLO)
    assert backup.calls == 0, "Неверный ключ никто не заметит: всё молча уходит запасному"


def test_all_failed(task):
    with pytest.raises(task.Temporary):
        task.LLM([Fake("a", False, task.Temporary()), Fake("b", True, task.Temporary())]).ask(HELLO)


def test_private_data_stays_home(task):
    cloud, local = Fake("cloud", False), Fake("local", True)
    assert task.LLM([cloud, local]).ask(HELLO, private=True).provider == "local"
    assert cloud.calls == 0, "Личные данные ушли в облако"


def test_private_data_has_no_fallback_to_cloud(task):
    cloud = Fake("cloud", False)
    with pytest.raises(task.Temporary):
        task.LLM([Fake("local", True, task.Temporary()), cloud]).ask(HELLO, private=True)
    with pytest.raises(task.NoProvider):
        task.LLM([cloud]).ask(HELLO, private=True)
    assert cloud.calls == 0


def test_cut_answer_is_an_error(task):
    cut = {"content": "ТН-44", "finish": "length", "in": 60, "out": 5}
    with pytest.raises(task.Truncated):
        task.LLM([Fake("local", True, cut)]).ask(HELLO)


@pytest.mark.model
def test_real_model(task):
    from common.llm import call

    class Ollama:
        name, is_local = "ollama", True

        def send(self, messages, **params):
            r = call(messages, **params)
            return {"content": r.choices[0].message.content, "finish": r.choices[0].finish_reason,
                    "in": r.usage.prompt_tokens, "out": r.usage.completion_tokens}
    answer = task.LLM([Ollama()]).ask([{"role": "user", "content": "Столица Франции? Одно слово."}],
                                      private=True, temperature=0, max_tokens=20)
    assert "париж" in answer.text.lower() and answer.tokens_in > 0
