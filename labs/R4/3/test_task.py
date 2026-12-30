import pytest
import torch


def loop(model, x):
    """The slow and clear version: one head after another."""
    d = model.dim // model.heads
    q, k, v = model.qkv(x).chunk(3, dim=-1)
    answers = []
    for h in range(model.heads):
        part = slice(h * d, (h + 1) * d)
        scores = q[..., part] @ k[..., part].transpose(-2, -1) / d**0.5
        scores = scores.masked_fill(torch.ones(scores.shape[-2:]).triu(1).bool(), float("-inf"))
        answers.append(scores.softmax(-1) @ v[..., part])
    return model.out(torch.cat(answers, dim=-1))


@pytest.fixture
def model(task):
    torch.manual_seed(0)
    return task.MultiHead(12, 3)


def test_one_head(task):
    torch.manual_seed(0)
    model, x = task.MultiHead(8, 1), torch.randn(2, 5, 8)
    assert torch.allclose(model(x), loop(model, x), atol=1e-6)


def test_same_as_a_loop(model):
    x = torch.randn(2, 5, 12)
    assert model(x).shape == (2, 5, 12)
    assert torch.allclose(model(x), loop(model, x), atol=1e-6), "Ответ не совпал с циклом по головам"


def test_the_future_is_closed(model):
    x = torch.randn(1, 6, 12)
    changed = x.clone()
    changed[:, 4:] += 3
    assert torch.allclose(model(x)[:, :4], model(changed)[:, :4], atol=1e-6), "Изменили токены 4 и 5, а поменялись ответы прошлых"


def test_heads_do_not_change_the_number_of_weights(task):
    sizes = {h: sum(p.numel() for p in task.MultiHead(12, h).parameters()) for h in (1, 2, 3, 6)}
    assert set(sizes.values()) == {4 * 12 * 12}, sizes


def test_wrong_number_of_heads(task):
    with pytest.raises(ValueError):
        task.MultiHead(10, 3)
