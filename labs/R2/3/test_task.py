import random

import pytest


def measured(f, args, h=1e-6):
    result = []
    for i in range(len(args)):
        up, down = [a + h * (i == j) for j, a in enumerate(args)], [a - h * (i == j) for j, a in enumerate(args)]
        result.append((f(*up) - f(*down)) / (2 * h))
    return result


def check(task, f, args):
    values = [task.Value(a) for a in args]
    f(*values).backward()
    plain = lambda *numbers: f(*[task.Value(n) for n in numbers]).data  # noqa: E731
    assert [v.grad for v in values] == pytest.approx(measured(plain, args), abs=1e-5), "Слева градиент из backward, справа измеренный"


def test_one_neuron(task):
    check(task, lambda w, x, b: ((w * x + b).relu() - 4) ** 2, [2, 3, -1])


def test_tanh(task):
    check(task, lambda w, x: (w * x).tanh(), [0.5, 1.2])


def test_value_used_twice(task):
    check(task, lambda a: a * a + a, [3])
    check(task, lambda a: a + a, [3])
    check(task, lambda a: a**2 + a**3, [3])
    check(task, lambda a: a.relu() + a.relu() * 2, [3])


def test_relu_at_zero(task):
    a = task.Value(0)
    a.relu().backward()
    assert a.grad == 0


def test_ways_of_different_length(task):
    def f(a, b):
        c = a * b
        d = (c + 1) * c * a  # c is used at once and one step later
        return d + c.tanh() / (b + 5)

    check(task, f, [0.7, -0.4])


def test_order_of_a_small_value_used_late(task):
    def f(a):
        b = a * 2
        return b + ((b * 3).tanh() * 5 + 1) ** 2

    check(task, f, [0.1])


def test_two_examples_add_up(task):
    w = task.Value(1)
    for x, y in ((1, 3), (2, 5)):
        ((w * x - y) ** 2).backward()
    assert w.grad == pytest.approx(2 * (1 - 3) * 1 + 2 * (2 - 5) * 2)


def test_plain_numbers(task):
    check(task, lambda a: 3 - 2 / a + 1 * a - (1 + a) / 4, [2])


def test_long_sum(task):
    w = task.Value(0.5)
    total = 0
    for i in range(5000):
        total = total + w * (i % 3)
    total.backward()
    assert w.grad == pytest.approx(sum(i % 3 for i in range(5000)))


def test_same_as_torch(task):
    import torch

    rng = random.Random(0)
    numbers = [rng.uniform(-1, 1) for _ in range(9)]

    def net(p, x1, x2):
        h1, h2 = (p[0] * x1 + p[1] * x2 + p[2]).tanh(), (p[3] * x1 + p[4] * x2 + p[5]).relu()
        return p[6] * h1 + p[7] * h2 + p[8] + h1 * h2

    data = [(0.5, -1.0, 1.0), (1.5, 0.3, -1.0), (-0.7, 0.8, 0.5)]
    mine = [task.Value(n) for n in numbers]
    theirs = [torch.tensor(n, dtype=torch.float64, requires_grad=True) for n in numbers]
    for p in (mine, theirs):
        sum((net(p, a, b) - y) ** 2 for a, b, y in data).backward()
    assert [v.grad for v in mine] == pytest.approx([t.grad.item() for t in theirs])
