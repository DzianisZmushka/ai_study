import pytest
import torch
from torch.nn import functional as F

from R2.data import machines

torch.set_num_threads(1)


def tensors(n, seed):
    x, y = machines(n, seed)
    return torch.tensor(x), torch.tensor(y)


@pytest.fixture
def result(task):
    x, y = tensors(300, 0)
    val_x, val_y = tensors(150, 1)
    copies = x.clone(), y.clone(), val_x.clone(), val_y.clone()
    predict, history = task.train(x, y, val_x, val_y)
    assert all(torch.equal(a, b) for a, b in zip(copies, (x, y, val_x, val_y))), "Функция испортила входные данные"
    return predict, history


def test_first_epoch(result):
    train, val = result[1][0]
    assert max(train, val) < 1.2, f"После первой эпохи loss {train:.1f} и {val:.1f}, а у угадывания наугад 1.10"


def test_it_learns(result):
    predict, history = result
    assert len(history) == 30
    assert history[-1][0] < 0.35, f"Последний loss на обучении {history[-1][0]:.2f}"
    x, y = tensors(1000, 2)
    right = (predict(x).argmax(dim=1) == y).float().mean().item()
    assert right > 0.88, f"На новых станках верно {right:.0%}"


def test_best_epoch_is_returned(task):
    x, y = tensors(60, 3)
    val_x, val_y = tensors(150, 1)
    predict, history = task.train(x, y, val_x, val_y, epochs=60, lr=0.05)
    losses = [val for _, val in history]
    assert losses[-1] > min(losses) + 0.01, "Данные теста: последняя эпоха должна быть хуже лучшей"
    assert F.cross_entropy(predict(val_x), val_y).item() == pytest.approx(min(losses), abs=1e-4), "Вернулись веса не лучшей эпохи"


def test_repeatable(task):
    x, y = tensors(100, 0)
    assert task.train(x, y, x, y, epochs=3)[1] == task.train(x, y, x, y, epochs=3)[1]
