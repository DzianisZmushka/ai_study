import copy

import pytest
import torch
from torch import nn

from R5.mini import GPT

torch.set_num_threads(1)


@pytest.fixture
def model():
    torch.manual_seed(0)
    return GPT(20, 16, 1, 2, 16)


@pytest.fixture
def ids():
    return torch.randint(0, 20, (4, 16), generator=torch.Generator().manual_seed(1))


def test_nothing_changes_at_the_start(task, model, ids):
    before = model(ids)[0]
    task.add_lora(model, 4, 8)
    assert torch.allclose(model(ids)[0], before, atol=1e-6), "Сразу после add_lora модель отвечает иначе: ΔW должна начинаться с нуля"


def test_only_lora_is_trained(task, model):
    task.add_lora(model, 4, 8)
    trained = {name for name, w in model.named_parameters() if w.requires_grad}
    assert trained and all(name.endswith((".a", ".b")) for name in trained), f"Учатся не только A и B: {sorted(trained)[:4]}"
    assert not isinstance(model.head, task.LoRA), "head делит веса с token: его не оборачивают"
    assert sum(w.numel() for w in model.parameters() if w.requires_grad) == 4 * (16 + 48) + 4 * (16 + 16) + 4 * (16 + 64) + 4 * (64 + 16)


def test_merge_gives_the_same_answers(task, model, ids):
    task.add_lora(model, 2, 6)
    with torch.no_grad():
        for m in model.modules():
            if isinstance(m, task.LoRA):
                m.b.normal_()
    wrapped = model(ids)[0]
    task.merge_lora(model)
    assert not any(isinstance(m, task.LoRA) for m in model.modules())
    assert torch.allclose(model(ids)[0], wrapped, atol=1e-4), "После слияния ответы другие: проверь множитель alpha / rank"
