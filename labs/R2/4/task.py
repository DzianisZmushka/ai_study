"""A classifier with one hidden layer, the gradients by hand. AI wrote loss_and_grads. With a tiny step the loss goes down, so it "works".
Compare the gradients with measured ones (R1.3) and fix the function. init and forward are right.

params: W1 (inputs × hidden), b1 (hidden), W2 (hidden × classes), b2 (classes).
forward(params, x): x is examples × inputs. Returns (logits, h), h is the hidden layer after ReLU.

loss_and_grads(params, x, y): y is a list of right class numbers. Returns
  - loss: the mean cross-entropy over the examples, a float. Logits of 1000 must not give nan or inf;
  - grads: a dict with the same keys as params, every gradient has the shape of its parameter.
Do not change x, y and params.
"""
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
    p = np.exp(logits) / np.exp(logits).sum(axis=1, keepdims=True)
    loss = -np.log(p[rows, y]).mean()
    d = p.copy()
    d[rows, y] -= 1
    dh = d @ params["W2"].T
    grads = {"W1": x.T @ dh, "b1": dh.sum(), "W2": h.T @ d, "b2": d.sum(axis=0)}
    return loss, grads
