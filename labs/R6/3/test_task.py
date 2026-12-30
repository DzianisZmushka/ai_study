import pytest
import torch
from torch import nn

torch.set_num_threads(1)


@pytest.fixture(autouse=True)
def seed():
    torch.manual_seed(0)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.q_proj, self.v_proj, self.mlp = nn.Linear(16, 16, bias=False), nn.Linear(16, 8), nn.Linear(16, 16)

    def forward(self, x):
        return self.mlp(x + self.q_proj(x)) .sum(-1) + self.v_proj(x).sum(-1)


def trained(task, bias=True):
    """A layer after several real steps, so that a and b are not zero."""
    layer = task.LoRALinear(nn.Linear(12, 5, bias=bias), rank=3, alpha=12)
    x, y = torch.randn(64, 12), torch.randn(64, 5)
    optimizer = torch.optim.SGD([p for p in layer.parameters() if p.requires_grad], lr=0.05)
    for _ in range(20):
        optimizer.zero_grad()
        ((layer(x) - y) ** 2).mean().backward()
        optimizer.step()
    return layer


def test_zero_at_the_start(task):
    """Сразу после создания слой отвечает как исходный"""
    base, x = nn.Linear(12, 5), torch.randn(7, 12)
    before = base(x).detach()
    assert torch.equal(task.LoRALinear(base, 3, 6)(x), before), "Добавка не равна нулю: модель испорчена до первого шага"


def test_first_step_can_move(task):
    """На первом шаге у b есть градиент: слой не заморожен навсегда"""
    layer = task.LoRALinear(nn.Linear(12, 5), 3, 6)
    layer(torch.randn(7, 12)).square().sum().backward()
    assert layer.b.grad.abs().sum() > 0, "a и b обе нулевые: градиента нет ни у одной"


def test_base_does_not_learn(task):
    """Исходные веса не меняются при обучении"""
    base = nn.Linear(12, 5)
    layer = task.LoRALinear(base, 3, 6)
    layer(torch.randn(7, 12)).square().sum().backward()
    assert base.weight.grad is None and base.bias.grad is None, "Исходный слой получает градиент"
    assert layer.a.shape == (3, 12) and layer.b.shape == (5, 3)


@pytest.mark.parametrize("bias", [True, False])
def test_merge_gives_the_same_answers(task, bias):
    """Слитый слой отвечает так же, исходный не испорчен"""
    layer, x = trained(task, bias), torch.randn(9, 12)
    before = layer(x).detach()
    merged = layer.merge()
    assert type(merged) is nn.Linear and (merged.bias is not None) == bias
    assert torch.allclose(merged(x), before, atol=1e-5), "Ответы разошлись: проверь масштаб alpha / rank"
    assert torch.allclose(layer(x), before, atol=1e-5), "merge() изменил сам слой: добавка теперь считается дважды"


def test_scale(task):
    """Сила добавки — alpha / rank"""
    layer = task.LoRALinear(nn.Linear(4, 4, bias=False), rank=2, alpha=8)
    with torch.no_grad():
        layer.base.weight.zero_(), layer.a.copy_(torch.eye(2, 4)), layer.b.copy_(torch.eye(4, 2))
    assert torch.allclose(layer(torch.ones(1, 4)), torch.tensor([[4.0, 4.0, 0.0, 0.0]]))


def test_whole_model(task):
    """add_lora находит вложенные слои, остальное заморожено, счёт весов верен"""
    model = nn.Sequential(Block(), Block())
    x = torch.randn(3, 16)
    before = model[0](x).detach()
    assert task.add_lora(model, ["q_proj", "v_proj"], rank=2, alpha=4) is model
    assert isinstance(model[1].q_proj, task.LoRALinear), "Слой внутри блока не заменён"
    assert type(model[0].mlp) is nn.Linear and not model[0].mlp.weight.requires_grad, "mlp не просили учить"
    assert torch.allclose(model[0](x), before)
    assert task.trainable(model) == 2 * (2 * (16 + 16) + 2 * (16 + 8)), f"Учится {task.trainable(model)} весов"
