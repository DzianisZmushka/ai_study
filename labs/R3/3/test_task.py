import torch
from torch.nn import functional as F

torch.set_num_threads(1)


def test_split_keeps_the_text(task):
    train, val = task.split(torch.arange(100), 0.9)
    assert train.tolist() == list(range(90)) and val.tolist() == list(range(90, 100)), "Текст перемешан или разрезан не там"


def test_answer_is_not_in_the_window(task):
    x, y = task.windows(torch.tensor([10, 11, 12, 13, 14]), 3)
    assert x.tolist() == [[10, 11, 12], [11, 12, 13]]
    assert y.tolist() == [13, 14], "Ответ — токен после окна"


def test_order_matters(task):
    torch.manual_seed(0)
    model = task.MLP(vocab=5, length=3, dim=4, hidden=8)
    out = model(torch.tensor([[0, 1, 2], [2, 1, 0]]))
    assert out.shape == (2, 5)
    assert not torch.allclose(out[0], out[1]), "«кот» и «ток» дают один ответ: порядок букв потерян"


def test_number_of_weights(task):
    model = task.MLP(vocab=76, length=8, dim=16, hidden=200)
    assert sum(p.numel() for p in model.parameters()) == 76 * 16 + (8 * 16 * 200 + 200) + (200 * 76 + 76)


def test_generation_uses_the_last_tokens(task):
    class Next(torch.nn.Module):
        length = 2

        def forward(self, x):  # always answers "the last token + 1"
            return F.one_hot((x[:, -1] + 1) % 10, 10) * 100.0

    assert task.generate(Next(), [0, 1, 2], 4) == [0, 1, 2, 3, 4, 5, 6]


def test_it_learns(task):
    torch.manual_seed(0)
    ids = torch.tensor([0, 1, 2, 3, 2, 1] * 40)  # after 2 goes 3 or 1: one token of context is not enough
    x, y = task.windows(ids, 2)
    model = task.MLP(vocab=4, length=2, dim=4, hidden=16)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.02)
    for _ in range(200):
        optimizer.zero_grad()
        F.cross_entropy(model(x), y).backward()
        optimizer.step()
    with torch.no_grad():
        assert model(torch.tensor([[1, 2], [3, 2]])).argmax(1).tolist() == [3, 1]
