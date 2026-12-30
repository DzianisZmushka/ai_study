import pytest
import torch


def test_center_square(task):
    x = torch.tensor([[1.0, 3.0], [10.0, 30.0]])
    assert task.center(x).tolist() == [[-1, 1], [-10, 10]], "Из строки вычтено чужое среднее"


def test_center_wide(task):
    result = task.center(torch.arange(12.0).reshape(3, 4))
    assert result.shape == (3, 4) and torch.allclose(result.mean(dim=1), torch.zeros(3))


def test_mse(task):
    target = torch.tensor([1.0, 2.0, 3.0])
    assert task.mse(target, target).item() == 0
    assert task.mse(target.reshape(3, 1), target).item() == 0, "Ответы точны, а ошибка не ноль: каждый сравнили с каждым"
    assert task.mse(torch.tensor([[2.0], [2.0], [5.0]]), target).item() == pytest.approx(5 / 3)


def test_mse_different_length(task):
    with pytest.raises(ValueError):
        task.mse(torch.zeros(3, 1), torch.zeros(4))
    with pytest.raises(ValueError):
        task.mse(torch.zeros(1), torch.zeros(4))


def test_split_heads(task):
    x = torch.arange(12).reshape(1, 3, 4)  # 3 tokens: 0..3, 4..7, 8..11
    result = task.split_heads(x, 2)
    assert result.shape == (1, 2, 3, 2)
    assert result[0, 0].tolist() == [[0, 1], [4, 5], [8, 9]], "Первая голова: начало каждого токена"
    assert result[0, 1].tolist() == [[2, 3], [6, 7], [10, 11]]


def test_split_heads_batch(task):
    x = torch.randn(2, 5, 6, generator=torch.Generator().manual_seed(0))
    result = task.split_heads(x, 3)
    assert torch.equal(result.transpose(1, 2).reshape(2, 5, 6), x)
    with pytest.raises(ValueError):
        task.split_heads(x, 4)
