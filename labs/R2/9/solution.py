import copy

import torch
from torch import nn
from torch.nn import functional as F


def train(x, y, val_x, val_y, epochs: int = 30, lr: float = 0.01, seed: int = 0):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(x.shape[1], 32), nn.ReLU(), nn.Linear(32, int(y.max()) + 1))
    optimizer = torch.optim.Adam(net.parameters(), lr=lr)
    mean, std = x.mean(dim=0), x.std(dim=0).clamp_min(1e-8)
    x, val_x = (x - mean) / std, (val_x - mean) / std
    history, best = [], None
    for _ in range(epochs):
        order = torch.randperm(len(x))
        for rows in order.split(32):  # one order for x and y
            optimizer.zero_grad()
            F.cross_entropy(net(x[rows]), y[rows]).backward()
            optimizer.step()
        with torch.no_grad():
            history.append((F.cross_entropy(net(x), y).item(), F.cross_entropy(net(val_x), val_y).item()))
        if history[-1][1] == min(val for _, val in history):
            best = copy.deepcopy(net.state_dict())  # state_dict returns the live weights, not a copy
    net.load_state_dict(best)

    def predict(raw_x):
        with torch.no_grad():
            return net((raw_x - mean) / std)

    return predict, history
