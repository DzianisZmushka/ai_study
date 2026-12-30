import numpy as np


def init(inputs: int, hidden: int, classes: int, seed: int = 0) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    return {
        "W1": rng.normal(size=(inputs, hidden)) * (2 / inputs) ** 0.5,
        "b1": np.zeros(hidden),
        "W2": rng.normal(size=(hidden, classes)) * hidden**-0.5,
        "b2": np.zeros(classes),
    }


def forward(params: dict, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    h = np.maximum(0, x @ params["W1"] + params["b1"])
    return h @ params["W2"] + params["b2"], h


def loss_and_grads(params: dict, x: np.ndarray, y: np.ndarray) -> tuple[float, dict[str, np.ndarray]]:
    logits, h = forward(params, x)
    rows = np.arange(len(x))
    shifted = logits - logits.max(axis=1, keepdims=True)
    logp = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    d = np.exp(logp)
    d[rows, y] -= 1
    d /= len(x)  # the loss is a mean over the examples
    dh = d @ params["W2"].T * (h > 0)  # a silent neuron passes nothing back
    grads = {"W1": x.T @ dh, "b1": dh.sum(axis=0), "W2": h.T @ d, "b2": d.sum(axis=0)}
    return float(-logp[rows, y].mean()), grads
