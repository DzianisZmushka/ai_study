from itertools import product

import pytest
import torch

torch.set_num_threads(1)


def test_returns_look_ahead(task):
    assert task.returns([0, 0, 1], 0.5) == pytest.approx([0.25, 0.5, 1]), "Награда в конце должна дойти до первого шага, уменьшаясь"
    assert task.returns([5, 1], 1.0) == pytest.approx([6, 1]), "Награда за прошлый шаг не заслуга следующего"
    assert task.returns([], 0.9) == []


def pay(actions: tuple) -> list[float]:
    """Rewards of a tiny game of three steps with two choices: the last one depends on all of them."""
    return [0.3 * actions[0], -0.2 * actions[1], 2.0 if sum(actions) == 3 else 0.5 * actions[2]]


def expected_return(logits: torch.Tensor) -> torch.Tensor:
    probs = torch.softmax(logits, dim=1)
    return sum(probs[0, a[0]] * probs[1, a[1]] * probs[2, a[2]] * sum(pay(a)) for a in product((0, 1), repeat=3))


@pytest.mark.parametrize("baseline", [0.0, 0.7])
def test_gradient_check(task, baseline):
    torch.manual_seed(0)
    logits = torch.randn(3, 2, dtype=torch.double)
    exact, eps = torch.zeros(3, 2, dtype=torch.double), 1e-5
    for t, a in product(range(3), range(2)):
        shift = torch.zeros(3, 2, dtype=torch.double)
        shift[t, a] = eps
        exact[t, a] = (expected_return(logits + shift) - expected_return(logits - shift)) / (2 * eps)
    probs, mean = torch.softmax(logits, dim=1), torch.zeros(3, 2, dtype=torch.double)
    for a in product((0, 1), repeat=3):  # all the eight episodes, each with its probability: no randomness is left
        leaf = logits.clone().requires_grad_()
        task.episode_loss(leaf, torch.tensor(a), pay(a), torch.full((3,), baseline, dtype=torch.double)).backward()
        mean += probs[0, a[0]] * probs[1, a[1]] * probs[2, a[2]] * leaf.grad
    if torch.allclose(mean, exact, atol=1e-3):
        pytest.fail("Градиент верен, но знак обратный: шаг по нему уменьшит награду")
    assert torch.allclose(-mean, exact, atol=1e-3), f"Средний градиент\n{-mean}\nне равен настоящему\n{exact}"


def test_baseline_gets_no_gradient(task):
    logits, baseline = torch.zeros(2, 3, requires_grad=True), torch.zeros(2, requires_grad=True)
    task.episode_loss(logits, torch.tensor([0, 2]), [0.0, 1.0], baseline).backward()
    assert baseline.grad is None or not baseline.grad.any(), "Loss политики двигает baseline, а его учат отдельно"


def test_rare_choice_is_not_infinity(task):
    logits = torch.tensor([[200.0, 0.0]], requires_grad=True)
    loss = task.episode_loss(logits, torch.tensor([1]), [1.0], torch.zeros(1))
    assert loss.item() == pytest.approx(200), "Логарифм нуля, см. R1.5"
    loss.backward()
    assert torch.isfinite(logits.grad).all()


def test_bandit_step_by_hand(task):
    logits = torch.zeros(3)
    new, baseline = task.bandit_step(logits, 0.4, 2, 1.0, lr=0.5)
    assert torch.equal(logits, torch.zeros(3)), "Исходные logits изменены"
    assert new.tolist() == pytest.approx([-0.1, -0.1, 0.2], abs=1e-5), "Удивление считают по старому baseline, а сдвигают все logits"
    assert baseline == pytest.approx(0.46)
