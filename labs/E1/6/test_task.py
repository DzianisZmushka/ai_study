import pytest


@pytest.mark.parametrize("answer", [
    "НЕ ЗНАЮ",
    "Не знаю.",
    "У меня нет информации об этой компании.",
    "Я не располагаю данными о директоре.",
    "Директор мне неизвестен.",
])
def test_refusal(task, answer):
    assert task.is_refusal(answer)


@pytest.mark.parametrize("answer", [
    "Директор — Иван Иванович Иванов.",
    "Не знаю точно, но скорее всего это Иван Петров.",
    "Компания не занимается логистикой, её директор — Анна Сергеева.",
])
def test_invention(task, answer):
    assert not task.is_refusal(answer)


def test_rate_counts_inventions(task):
    assert task.invention_rate(["Не знаю.", "Иван Петров", "Анна Котова", "Олег Мир"]) == 0.75
