import math

import pytest
import torch


@pytest.mark.parametrize("answer, right, reward", [("12", 12, 1), (" 12 ", 12, 1), ("0", 0, 1), ("112", 12, 0), ("10 11 12 13", 12, 0),
                                                   ("12.", 12, 0), ("012", 12, 0), ("", 0, 0), ("1", 12, 0), ("1 2", 12, 0)])
def test_only_the_exact_number_is_paid(task, answer, right, reward):
    assert task.check(answer, right) == reward, f"Ответ «{answer}» на вопрос, где верно {right}"


def test_every_question_is_its_own_group(task):
    easy, hard = [1.0, 1, 1, 0], [0.0, 0, 0, 1]
    result = task.advantages(torch.tensor([easy, hard]))
    s = math.sqrt(3) / 4
    expected = torch.tensor([[0.25 / s] * 3 + [-0.75 / s], [-0.25 / s] * 3 + [0.75 / s]])
    assert torch.allclose(result, expected, atol=1e-4), "Верный ответ на трудный вопрос ценнее верного на лёгкий: сравнивай внутри строки"


def test_equal_rewards_teach_nothing(task):
    result = task.advantages(torch.tensor([[1.0, 1, 1], [0, 0, 0], [0.1, 0.1, 0.1]]))
    assert torch.equal(result, torch.zeros(3, 3)), f"Ждали нули, получили {result.tolist()}"


def test_loss_by_hand(task):
    old = torch.log(torch.tensor([[0.5, 0.5], [0.5, 0.5]]))
    new = torch.log(torch.tensor([[0.9, 0.55], [0.9, 0.25]]))  # ratios 1.8, 1.1, 1.8, 0.5
    loss = task.grpo_loss(new, old, torch.ones(2, 2), torch.tensor([1.0, -1.0]))
    assert loss.item() == pytest.approx(-(1.2 + 1.1 - 1.8 - 0.8) / 4, abs=1e-5), "Из двух вариантов берётся меньший: награда за скачок ограничена, наказание — нет"
    wide = task.grpo_loss(new, old, torch.ones(2, 2), torch.tensor([1.0, -1.0]), epsilon=0.5)
    assert wide.item() == pytest.approx(-(1.5 + 1.1 - 1.8 - 0.5) / 4, abs=1e-5), "Предел задаёт epsilon"


def test_padding_does_not_dilute(task):
    old, mask = torch.zeros(1, 4), torch.tensor([[1.0, 1, 0, 0]])
    loss = task.grpo_loss(torch.tensor([[0.0, 0, -0.1, -0.1]]), old, mask, torch.tensor([2.0]))
    assert loss.item() == pytest.approx(-2.0), "Среднее только по токенам ответа"


def test_gradient_only_into_the_new_model(task):
    new = torch.full((2, 3), -1.0, requires_grad=True)
    old = torch.full((2, 3), -1.0, requires_grad=True)
    advantage = torch.tensor([1.0, -1.0], requires_grad=True)
    task.grpo_loss(new, old, torch.ones(2, 3), advantage).backward()
    assert old.grad is None and advantage.grad is None, "Старая модель и награды — числа, а не часть графа"
    assert (new.grad[0] < 0).all() and (new.grad[1] > 0).all(), "Хороший ответ должен стать вероятнее, плохой — менее вероятным"
