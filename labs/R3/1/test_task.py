import math

import pytest
import torch

IDS = torch.tensor([0, 1, 0, 1, 0, 2, 1, 1])  # a b a b a c b b


def test_repeated_pairs_are_counted(task):
    assert task.counts(IDS, 3).tolist() == [[0, 2, 1], [2, 1, 0], [0, 1, 0]], "Пара a→b встретилась дважды, b→a тоже"


def test_rows_are_distributions(task):
    table = torch.tensor([[0.0, 2, 1], [2, 1, 0], [0, 1, 0]])
    probs = task.probabilities(table, 1)
    assert probs.sum(dim=1).tolist() == pytest.approx([1, 1, 1]), "Сумма каждой строки должна быть 1"
    assert probs[0].tolist() == pytest.approx([1 / 6, 3 / 6, 2 / 6])
    assert table[0].tolist() == [0, 2, 1], "Исходная таблица изменилась"


def test_loss_by_hand(task):
    probs = torch.tensor([[0.5, 0.25, 0.25], [0.1, 0.8, 0.1], [0.2, 0.2, 0.6]])
    expected = -(math.log(0.25) + math.log(0.8) + math.log(0.1)) / 3  # 0→1, 1→1, 1→2
    assert task.loss(probs, torch.tensor([0, 1, 1, 2])) == pytest.approx(expected, abs=1e-5)


def test_uniform_model_has_log_v(task):
    probs = torch.full((76, 76), 1 / 76)
    assert task.loss(probs, torch.arange(76)) == pytest.approx(math.log(76), abs=1e-4)


def test_real_text(task):
    from R3.corpus import load

    train, val, vocab = load()
    probs = task.probabilities(task.counts(train, len(vocab)))
    assert 2.3 < task.loss(probs, val) < 2.6, "На проверочном тексте верная bigram-модель даёт от 2,3 до 2,6"
