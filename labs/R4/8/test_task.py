from collections import Counter

import pytest
import torch

torch.set_num_threads(1)


@pytest.fixture
def model(task):
    torch.manual_seed(0)
    return task.GPT(vocab=20, length=24, layers=2, heads=2, dim=16)


@pytest.fixture
def ids():
    return torch.randint(20, (2, 10), generator=torch.Generator().manual_seed(1))


def run_in_parts(model, ids, sizes):
    answers, cache, start = [], None, 0
    for size in sizes:
        logits, cache = model(ids[:, start : start + size], cache)
        answers.append(logits)
        start += size
    return torch.cat(answers, dim=1), cache


@torch.no_grad()
@pytest.mark.parametrize("sizes", [[10], [9, 1], [1] * 10, [4, 3, 3]], ids=["сразу", "9+1", "по одному", "4+3+3"])
def test_same_logits_with_the_cache(model, ids, sizes):
    whole = model(ids)[0]
    parts, _ = run_in_parts(model, ids, sizes)
    assert torch.allclose(whole, parts, atol=1e-5), "С кешем ответы другие"


@torch.no_grad()
def test_what_the_cache_holds(model, ids):
    cache = run_in_parts(model, ids, [4, 6])[1]
    assert len(cache) == 2 and [t.shape for t in cache[0]] == [(2, 2, 10, 8)] * 2


@torch.no_grad()
def test_too_long(model, ids):
    cache = model(torch.zeros(1, 24, dtype=torch.long))[1]
    with pytest.raises(ValueError):
        model(torch.zeros(1, 1, dtype=torch.long), cache)


def test_same_text(task, model):
    start = [3, 1, 4]
    assert task.generate(model, start, 20, cache=True) == task.generate(model, start, 20, cache=False)


def shares(task, **options):
    generator = torch.Generator().manual_seed(0)
    logits = torch.tensor([2.0, 1.0, 0.0])
    drawn = Counter(task.sample(logits, generator=generator, **options) for _ in range(4000))
    return [drawn[i] / 4000 for i in range(3)]


def test_temperature(task):
    assert shares(task, temperature=1.0) == pytest.approx([0.665, 0.245, 0.090], abs=0.03)
    assert shares(task, temperature=0.5) == pytest.approx([0.867, 0.117, 0.016], abs=0.03), "Температура 0,5 должна усилить лидера"
    assert shares(task, temperature=0) == [1, 0, 0], "Температура 0 — всегда самый вероятный"


def test_top_k(task):
    assert shares(task, temperature=1.0, top_k=2) == pytest.approx([0.731, 0.269, 0], abs=0.03)
