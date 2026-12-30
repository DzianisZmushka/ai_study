"""The training does not train. AI wrote it, there are no errors in the console. Look at the curves with
`uv run python R2/9/show.py`, find the reasons one by one and fix the function.

train(x, y, val_x, val_y, epochs, lr, seed): x is rows × columns with raw numbers: some columns are 0…5, some are thousands.
  y is class numbers. The net and Adam with this lr stay as they are. Returns (predict, history):
  - history: for every epoch a pair (train loss, val loss), both measured after the epoch on all the data;
  - predict(raw_x): logits for new raw rows, made with the weights of the epoch with the lowest val loss.
Statistics for scaling are taken from x only. The same seed gives the same result. Do not change the arguments.
"""
import torch
from torch import nn
from torch.nn import functional as F


def train(x, y, val_x, val_y, epochs: int = 30, lr: float = 0.01, seed: int = 0):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(x.shape[1], 32), nn.ReLU(), nn.Linear(32, int(y.max()) + 1))
    optimizer = torch.optim.Adam(net.parameters(), lr=lr)
    history, best = [], None
    for _ in range(epochs):
        x = x[torch.randperm(len(x))]
        for i in range(0, len(x), 32):
            optimizer.zero_grad()
            F.cross_entropy(net(x[i : i + 32]), y[i : i + 32]).backward()
            optimizer.step()
        with torch.no_grad():
            history.append((F.cross_entropy(net(x), y).item(), F.cross_entropy(net(val_x), val_y).item()))
        if history[-1][1] == min(val for _, val in history):
            best = net.state_dict()
    net.load_state_dict(best)

    def predict(raw_x):
        with torch.no_grad():
            return net(raw_x)

    return predict, history
