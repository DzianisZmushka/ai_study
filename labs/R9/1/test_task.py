import pytest
import torch


def norm(x):
    return x / x.pow(2).mean(-1, keepdim=True).sqrt() * torch.tensor([1.0, 4.0])


TABLE = torch.tensor([[1.0, 0.0], [0.0, 1.0], [-1.0, -1.0]])


def test_lens_ends_with_the_answer_of_the_model(task):
    last = torch.tensor([[9.0, 9.0], [3.0, 1.0]])
    result = task.lens([last * 0.1, last], norm, TABLE)
    assert len(result) == 2 and result[1].sum().item() == pytest.approx(1)
    truth = (norm(last[-1]) @ TABLE.T).softmax(-1)
    assert torch.allclose(result[1], truth), "На последнем слое линза обязана дать ответ самой модели: где норма?"


def test_lens_position(task):
    x = torch.tensor([[9.0, 0.0], [0.0, 9.0]])
    assert [task.lens([x], norm, TABLE, position=p)[0].argmax().item() for p in (0, 1)] == [0, 1]


def test_rank_starts_from_one(task):
    p = torch.tensor([0.1, 0.6, 0.3])
    assert [task.rank(p, i) for i in range(3)] == [3, 1, 2]
    assert task.rank(torch.tensor([0.4, 0.4, 0.2]), 1) == 1, "Равные делят лучшее место"


def test_settled_means_until_the_end(task):
    assert task.settled([50, 1, 7, 2, 1, 1]) == 4, "Слой 1 угадал случайно: потом ответ снова потерян"
    assert task.settled([50, 1, 7]) is None
    assert task.settled([1, 1]) == 0


def test_induction_looks_at_the_next_token(task):
    # A B C A: the second A must look at B
    look = torch.zeros(3, 4, 4)
    look[0, 3, 1] = 1  # after the previous A
    look[1, 3, 0] = 1  # the previous A itself
    look[2, 3, 2] = 1  # just the previous token
    assert task.induction(look, [5, 6, 7, 5]) == [1, 0, 0]


def test_induction_takes_the_nearest_occurrence(task):
    look = torch.zeros(1, 5, 5)
    look[0, 2, 1] = 1.0  # A B A: look at B
    look[0, 4, 3] = 0.5  # A B A C A: the nearest previous A is at 2
    assert task.induction(look, [5, 6, 5, 7, 5]) == [0.75]


def test_nothing_repeats(task):
    with pytest.raises(ValueError):
        task.induction(torch.zeros(2, 3, 3), [1, 2, 3])
