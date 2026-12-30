import pytest
import torch
from torch.nn import functional as F

from R2.data import spirals

torch.set_num_threads(1)


@pytest.fixture
def data():
    x, y = spirals(150)
    return torch.tensor(x), torch.tensor(y)


def test_all_weights_are_visible(task):
    net = task.Net([2, 32, 16, 3])
    assert sum(p.numel() for p in net.parameters()) == 96 + 528 + 51, "Оптимизатор видит не все веса"


def test_output_is_logits(task, data):
    torch.manual_seed(0)
    assert not torch.allclose(task.Net([2, 8, 3])(data[0]).sum(dim=1), torch.ones(150)), "Сумма ответов 1: это уже вероятности"


def test_first_steps_are_plain_sgd(task, data):
    x, y = data
    torch.manual_seed(0)
    net = task.Net([2, 8, 3])
    w = [p.detach().clone().requires_grad_() for p in net.parameters()]
    assert len(w) == 4, "Сначала сделай видимыми все веса: два слоя, у каждого веса и сдвиги"
    expected = []
    for _ in range(3):
        loss = F.cross_entropy(F.relu(x @ w[0].T + w[1]) @ w[2].T + w[3], y)
        expected.append(loss.item())
        w = [(p - 0.5 * g).detach().requires_grad_() for p, g in zip(w, torch.autograd.grad(loss, w))]
    losses = task.train(net, x, y, steps=3, lr=0.5)
    assert all(isinstance(v, float) for v in losses), "Нужно обычное число, loss.item(): тензор тянет за собой граф своего шага"
    assert losses == pytest.approx(expected, abs=1e-5), "Второй и третий шаг: градиент должен быть только свой"


def test_it_learns(task, data):
    x, y = data
    torch.manual_seed(0)
    net = task.Net([2, 32, 32, 3])
    task.train(net, x, y, steps=300, lr=0.5)
    assert task.accuracy(net, x, y) >= 0.95


def test_dropout_only_in_training(task, data):
    x, y = data
    torch.manual_seed(0)
    net = task.Net([2, 64, 3], dropout=0.5)
    net.train()
    assert not torch.equal(net(x), net(x)), "При обучении dropout должен выключать случайные нейроны, ответы двух запусков различаются"
    assert len({task.accuracy(net, x, y) for _ in range(5)}) == 1, "Одна и та же сеть, а точность разная"
    assert net.training, "После замера сеть должна вернуться в режим обучения"
    net.eval()
    task.accuracy(net, x, y)
    assert not net.training
    task.train(net, x, y, steps=1, lr=0.1)
    assert net.training, "Обучение включает свой режим само"
