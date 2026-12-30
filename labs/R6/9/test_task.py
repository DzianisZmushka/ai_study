import math

import pytest
import torch

E = torch.eye(4)


def test_number_by_hand(task):
    """Два вопроса, два документа, числа с бумаги"""
    queries, documents = E[:2], torch.stack([E[0], (E[0] + E[1]) / math.sqrt(2)])
    # question 0: cosines 1 and 0.707; question 1: 0 and 0.707
    c = 1 / math.sqrt(2)
    right = (math.log(1 + math.exp(10 * (c - 1))) + math.log(1 + math.exp(-10 * c))) / 2
    assert task.mnr_loss(queries, documents, [7, 8], scale=10).item() == pytest.approx(right, rel=1e-3)


def test_length_does_not_matter(task):
    """Сходство — косинус: длина вектора не влияет"""
    torch.manual_seed(0)
    q, d = torch.randn(5, 8), torch.randn(5, 8)
    a, b = task.mnr_loss(q, d, list(range(5))), task.mnr_loss(3 * q, 7 * d, list(range(5)))
    assert torch.allclose(a, b, atol=1e-5), "Модель сможет уменьшать loss, просто удлиняя векторы"


def test_the_same_document_twice(task):
    """Два вопроса к одному документу не делают его неверным ответом"""
    queries = torch.stack([E[0], E[0], E[1]])
    documents = torch.stack([E[0], E[0], E[1]])
    assert task.mnr_loss(queries, documents, [5, 5, 6]).item() < 1e-3, "Верный документ наказан за то, что стоит в порции дважды"
    extra = task.mnr_loss(E[:2], E[[0, 1, 0]], [5, 6, 5]).item()  # the copy came with the hard negatives
    assert extra < 1e-3, "Копия верного документа среди трудных примеров тоже не ошибка"


def test_extra_negatives(task):
    """Трудные примеры добавляются к каждому вопросу"""
    queries, documents = E[:2], E[:2]
    easy = task.mnr_loss(queries, torch.cat([documents, E[2:3]]), [1, 2, 3], scale=5).item()
    difficult = task.mnr_loss(queries, torch.cat([documents, (E[0:1] + E[1:2])]), [1, 2, 4], scale=5).item()
    assert difficult > easy > 0


def test_hard_negatives(task):
    """Похожие, но неверные. Верные документы не попадают"""
    matrix = torch.nn.functional.normalize(torch.tensor([[1.0, 0, 0], [0.9, 0.1, 0], [0.5, 0.5, 0], [0, 0, 1]]), dim=-1)
    assert task.hard(matrix[:1], matrix, [{0, 1}], 2) == [[2, 3]]
    assert task.hard(matrix[[0, 3]], matrix, [{0}, {3}], 1)[0] == [1]
