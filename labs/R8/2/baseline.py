"""What a baseline does: the same bandit as in R8.1, the policy is three logits. About 5 seconds.

Usage: uv run python R8/2/baseline.py
"""
import numpy as np

CLOSES = np.array([0.30, 0.50, 0.60])
RUNS = 1000


def softmax(logits: np.ndarray) -> np.ndarray:
    powers = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return powers / powers.sum(axis=-1, keepdims=True)


def sample(probs: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    return (rng.random((len(probs), 1)) > probs.cumsum(axis=1)).sum(axis=1).clip(max=2)


def one_gradient(shift: float, baseline: float) -> tuple[float, float]:
    """The logit of the best version, equal probabilities: mean and spread of one-ticket estimates of its gradient."""
    rng, n = np.random.default_rng(0), 1_000_000
    choice = sample(np.full((n, 3), 1 / 3), rng)
    reward = (rng.random(n) < CLOSES[choice]) + shift
    grads = ((choice == 2) - 1 / 3) * (reward - baseline)
    return grads.mean(), grads.std()


def learn(shift: float, use_baseline: bool, lr: float, steps: int = 1000) -> np.ndarray:
    """RUNS policies learn at once, one ticket per step. Returns the final probabilities."""
    rng, rows = np.random.default_rng(1), np.arange(RUNS)
    logits, mean = np.zeros((RUNS, 3)), np.zeros(RUNS)
    for step in range(1, steps + 1):
        probs = softmax(logits)
        choice = sample(probs, rng)
        reward = (rng.random(RUNS) < CLOSES[choice]) + shift
        score = -probs
        score[rows, choice] += 1
        advantage = reward - mean if use_baseline and step > 1 else reward * (not use_baseline)
        logits += lr * advantage[:, None] * score
        mean += (reward - mean) / step  # the mean of the rewards so far, the current one is not used above
    return softmax(logits)


print("one ticket, gradient for the logit of the best version. The exact value:", f"{(CLOSES[2] - CLOSES.mean()) / 3:.4f}")
for shift, baseline in ((0, 0), (0, 0.467), (10, 0), (10, 10.467)):
    mean, spread = one_gradient(shift, baseline)
    print(f"  reward {shift}…{shift + 1:<3} baseline {baseline:<7} mean {mean:>7.4f}   spread {spread:.3f}")
print(f"\n{RUNS} runs of 1000 tickets")
for shift in (0, 10):
    for lr in (0.01, 0.1, 0.5):
        for use_baseline in (False, True):
            probs = learn(shift, use_baseline, lr)
            print(f"  reward {shift}…{shift + 1:<3} lr {lr:<5} baseline {'yes' if use_baseline else 'no ':<4} probability of the best: {probs[:, 2].mean():.2f}"
                  f"   stuck on a wrong one (> 90%): {(probs[:, :2].max(axis=1) > 0.9).mean():>4.0%}   closed per 100: {(probs @ CLOSES).mean() * 100:.1f}")
