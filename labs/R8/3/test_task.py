import math

import pytest
import torch


def table(rows: list[list[list[float]]]) -> torch.Tensor:
    """Probabilities written by hand → logits."""
    return torch.log(torch.tensor(rows))


def test_logits_are_about_the_next_token(task):
    logits = table([[[0.7, 0.2, 0.1], [0.1, 0.6, 0.3], [0.2, 0.2, 0.6], [0.4, 0.3, 0.3]]])
    tokens, mask = torch.tensor([[0, 1, 2, 0]]), torch.tensor([[0.0, 0, 1, 1]])
    # the prompt: 0 1, the answer: 2 0. P(2 | place 1) = 0.3, P(0 | place 2) = 0.2
    assert task.answer_logp(logits, tokens, mask).item() == pytest.approx(math.log(0.3 * 0.2), abs=1e-5), "Ждали ln(0.3 · 0.2)"


def test_prompt_and_padding_do_not_count(task):
    logits = torch.zeros(1, 6, 4)
    tokens, mask = torch.tensor([[1, 2, 3, 1, 0, 0]]), torch.tensor([[0.0, 0, 1, 1, 0, 0]])
    first = task.answer_logp(logits, tokens, mask).item()
    logits[0, 0, 2] = logits[0, 3, 0] = 5  # the model is now sure about the prompt and about the padding
    assert task.answer_logp(logits, tokens, mask).item() == pytest.approx(first), "Изменились только промпт и заполнитель, а ответ прежний"
    assert first == pytest.approx(2 * math.log(1 / 4), abs=1e-5), "Вероятность ответа — сумма логарифмов, а не среднее"


def test_reward_loss(task):
    good, bad = torch.tensor([2.0, 0.0]), torch.tensor([1.0, 0.0])
    assert task.reward_loss(good, bad).item() == pytest.approx((0.31326 + 0.69315) / 2, abs=1e-4)
    far = torch.tensor([-1000.0], requires_grad=True)
    loss = task.reward_loss(far, torch.zeros(1))
    assert loss.item() == pytest.approx(1000), "Модель грубо ошиблась в паре: loss большой, но не бесконечный"
    loss.backward()
    assert far.grad.item() == pytest.approx(-1)


def test_dpo_starts_from_ln2(task):
    ref = torch.tensor([-10.0, -40.0]), torch.tensor([-30.0, -5.0])
    loss, wins = task.dpo_loss(*ref, *ref, beta=0.1)
    assert loss.item() == pytest.approx(math.log(2)), "Модель ещё не отличается от исходной: loss = ln 2 при любом beta"
    assert wins == 0, "Очки равны, выигравших пар нет"


def test_dpo_by_hand(task):
    loss, wins = task.dpo_loss(torch.tensor([-12.0]), torch.tensor([-20.0]), torch.tensor([-14.0]), torch.tensor([-17.0]), beta=0.1)
    assert loss.item() == pytest.approx(-math.log(1 / (1 + math.exp(-0.5))), abs=1e-5), "beta умножает разность внутри сигмоиды"
    assert wins == 1
    _, wins = task.dpo_loss(torch.tensor([-12.0]), torch.tensor([-20.0]), torch.tensor([-10.0]), torch.tensor([-25.0]), beta=0.1)
    assert wins == 0, "Хороший ответ вероятнее плохого, но он был вероятнее и раньше. Сравнивай с исходной моделью"


def test_reference_is_frozen(task):
    new, ref = [torch.tensor([v], requires_grad=True) for v in (-5.0, -6.0)], [torch.tensor([v], requires_grad=True) for v in (-5.5, -5.0)]
    task.dpo_loss(*new, *ref, beta=0.5)[0].backward()
    assert all(r.grad is None or not r.grad.any() for r in ref), "Градиент ушёл в исходную модель"
    assert new[0].grad.item() < 0 < new[1].grad.item()
