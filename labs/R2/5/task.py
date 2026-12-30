"""A classifier in PyTorch. AI wrote it. Nothing fails and the loss goes down a little, but the net learns badly.

Net(sizes, dropout=0): linear layers of these sizes, for example [2, 32, 32, 3]: 2 inputs, two hidden layers, 3 classes.
  After every hidden layer ReLU and then dropout. The output is logits, as F.cross_entropy expects.
  All the weights must be visible to an optimizer through net.parameters().
train(net, x, y, steps, lr): `steps` steps of plain torch.optim.SGD on all the examples, the loss is cross-entropy.
  Returns the losses before every step as plain floats. Every step uses only its own gradient.
  Switches the net to the train mode itself.
accuracy(net, x, y): the share of right answers, a float. Dropout is off, no graph is built.
  After the call the net is in the same mode (train or eval) as before it.
"""
import torch
from torch import nn
from torch.nn import functional as F


class Net(nn.Module):
    def __init__(self, sizes: list[int], dropout: float = 0.0):
        super().__init__()
        self.hidden = [nn.Linear(a, b) for a, b in zip(sizes, sizes[1:-1])]
        self.last = nn.Linear(sizes[-2], sizes[-1])
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        for layer in self.hidden:
            x = self.dropout(F.relu(layer(x)))
        return F.softmax(self.last(x), dim=1)


def train(net: nn.Module, x: torch.Tensor, y: torch.Tensor, steps: int, lr: float) -> list[float]:
    optimizer = torch.optim.SGD(net.parameters(), lr=lr)
    losses = []
    for _ in range(steps):
        loss = F.cross_entropy(net(x), y)
        loss.backward()
        optimizer.step()
        losses.append(loss)
    return losses


def accuracy(net: nn.Module, x: torch.Tensor, y: torch.Tensor) -> float:
    return (net(x).argmax(dim=1) == y).float().mean().item()
