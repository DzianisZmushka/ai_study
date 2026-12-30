import math

import pytest
import torch


def test_equal_models_have_no_loss(task):
    """Ученик, повторивший учителя, получает ноль"""
    logits = torch.tensor([[2.0, 0.0, -1.0], [0.5, 0.5, 3.0]])
    assert task.soft_loss(logits, logits, 2.0).item() == pytest.approx(0, abs=1e-6)
    assert task.soft_loss(logits, logits + 5, 2.0).item() == pytest.approx(0, abs=1e-6), "Общий сдвиг логитов ничего не меняет"


def test_number_by_hand(task):
    """Число, посчитанное на бумаге"""
    student, teacher = torch.zeros(1, 2), torch.tensor([[math.log(3.0), 0.0]])  # the teacher says 0.75 and 0.25
    right = 0.75 * math.log(0.75 / 0.5) + 0.25 * math.log(0.25 / 0.5)
    assert task.soft_loss(student, teacher, 1.0).item() == pytest.approx(right, rel=1e-4)
    assert task.soft_loss(student.repeat(4, 1), teacher.repeat(4, 1), 1.0).item() == pytest.approx(right, rel=1e-4), \
        "Среднее берут по строкам, а сумму — по классам"


def test_temperature(task):
    """T² возвращает градиенту размер, потерянный при делении на T"""
    torch.manual_seed(0)
    teacher = torch.randn(8, 5)

    def size(t):
        student = torch.zeros(8, 5, requires_grad=True)
        task.soft_loss(student, teacher, t).backward()
        return student.grad.norm().item()

    assert 0.5 < size(4.0) / size(1.0) < 2, "Градиент при T = 4 другого порядка: где T²?"


def test_teacher_is_fixed(task):
    """Учитель не учится"""
    student, teacher = torch.randn(3, 4, requires_grad=True), torch.randn(3, 4, requires_grad=True)
    task.soft_loss(student, teacher).backward()
    assert teacher.grad is None and student.grad is not None


def test_logits_from_probabilities(task):
    """Вероятность 0 не превращается в минус бесконечность"""
    probs = torch.tensor([[0.7, 0.3, 0.0]])
    logits = task.to_logits(probs)
    assert torch.isfinite(logits).all() and torch.allclose(torch.softmax(logits, -1), probs, atol=1e-4)
    assert (logits[0, 0] - logits[0, 2]).item() == pytest.approx(math.log(0.7 / 1e-6), rel=1e-3), "Вместо нуля нужна вероятность 1e-6"


def test_keep_only_sure_rows(task):
    """Уверенность — это наибольшая вероятность, в каком бы классе она ни стояла"""
    assert task.keep(torch.tensor([[0.1, 0.9], [0.95, 0.05], [0.45, 0.55]]), 0.9) == [0, 1]
