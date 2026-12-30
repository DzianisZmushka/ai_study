import pytest
import torch
from torch.nn import functional as F


@pytest.fixture
def qkv():
    torch.manual_seed(0)
    return torch.randn(3, 2, 5, 8).unbind(0)  # B = 2, T = 5, d = 8


def test_example_from_the_lesson(task):
    q = torch.tensor([[[1.0, 0], [0, 1], [1, 1]]])
    v = torch.tensor([[[10.0, 0], [0, 10], [5, 5]]])
    out, weights = task.attend(q, q, v)
    assert weights[0, 2].tolist() == pytest.approx([0.248, 0.248, 0.503], abs=0.001)
    assert out[0, 0].tolist() == pytest.approx([10, 0]), "Первый токен видит только себя"


def test_every_row_is_a_distribution(task, qkv):
    weights = task.attend(*qkv)[1]
    assert weights.shape == (2, 5, 5)
    assert torch.allclose(weights.sum(dim=-1), torch.ones(2, 5)), "Сумма весов каждого токена должна быть 1"


def test_future_has_no_weight(task, qkv):
    weights = task.attend(*qkv)[1]
    assert torch.equal(weights.triu(1), torch.zeros_like(weights)), "Есть вес у будущего токена"


def test_changing_the_future_does_not_change_the_past(task, qkv):
    q, k, v = qkv
    before = task.attend(q, k, v)[0]
    q2, k2, v2 = q.clone(), k.clone(), v.clone()
    for t in (q2, k2, v2):
        t[:, 3:] += 5
    after = task.attend(q2, k2, v2)[0]
    assert torch.allclose(before[:, :3], after[:, :3], atol=1e-6), "Изменили токены 3 и 4, а поменялись ответы токенов 0–2"


def test_scale(task):
    torch.manual_seed(1)
    q, k = torch.randn(2, 1, 64, 512).unbind(0)
    top = task.attend(q, k, k)[1][0, -1].max().item()
    assert top < 0.5, f"Наибольший вес последнего токена {top:.2f} на случайных данных: softmax выбирает один токен вместо смеси"


def test_same_as_torch(task, qkv):
    assert torch.allclose(task.attend(*qkv)[0], F.scaled_dot_product_attention(*qkv, is_causal=True), atol=1e-6)


def test_head(task):
    torch.manual_seed(0)
    head = task.Head(16, 4)
    assert head(torch.randn(2, 7, 16)).shape == (2, 7, 4)
    assert sum(p.numel() for p in head.parameters()) == 3 * 16 * 4
