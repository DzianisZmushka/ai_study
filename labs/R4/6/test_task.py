import math

import pytest
import torch

torch.set_num_threads(1)
SIZES = dict(vocab=76, length=32, layers=2, heads=4, dim=64)


@pytest.fixture
def model(task):
    torch.manual_seed(0)
    return task.GPT(**SIZES)


@pytest.fixture
def pair():
    from R3.corpus import batch, load

    return batch(load()[0], 8, 32, torch.Generator().manual_seed(0))


def test_number_of_weights(model):
    V, T, L, C = SIZES["vocab"], SIZES["length"], SIZES["layers"], SIZES["dim"]
    expected = V * C + T * C + L * (4 * C * C + 8 * C * C + 4 * C) + 2 * C
    count = sum(p.numel() for p in model.parameters())
    assert count == expected, f"Весов {count}, а по расчёту {expected}"


def test_loss_at_the_start(model, pair):
    loss = model(*pair)[1].item()
    assert loss == pytest.approx(math.log(76), abs=0.15), f"Loss до обучения {loss:.2f}, а у угадывания наугад 4.33"


def test_the_future_is_closed(model, pair):
    x = pair[0][:1]
    changed = x.clone()
    changed[:, 20:] = 0
    assert torch.allclose(model(x)[0][:, :20], model(changed)[0][:, :20], atol=1e-5), "Ответы зависят от будущих токенов"


def test_one_batch_by_heart(model, pair):
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-3)
    for _ in range(150):
        optimizer.zero_grad()
        loss = model(*pair)[1]
        loss.backward()
        optimizer.step()
    assert loss.item() < 0.3, f"Восемь кусков текста модель не выучила: loss {loss.item():.2f}"


def test_every_weight_gets_a_gradient(model, pair):
    model(*pair)[1].backward()
    silent = [name for name, p in model.named_parameters() if p.grad is None or not p.grad.any()]
    assert not silent, f"Без градиента: {silent}"


def test_no_targets_and_short_text(model):
    logits, loss = model(torch.tensor([[1, 2, 3]]))
    assert logits.shape == (1, 3, 76) and loss is None


def test_both_steps_only_add(task):
    block, x = task.Block(16, 2), torch.randn(1, 4, 16)
    for name, p in block.named_parameters():
        if not name.startswith("norm"):
            torch.nn.init.zeros_(p)
    assert torch.allclose(block(x), x), "С нулевыми весами attention и MLP ничего не прибавляют, x должен пройти насквозь"


def test_too_long(model):
    with pytest.raises(ValueError):
        model(torch.zeros(1, 33, dtype=torch.long))
