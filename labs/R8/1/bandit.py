"""Three versions of a reply, the share of closed tickets is unknown to the agent. A few seconds.

Usage: uv run python R8/1/bandit.py [tickets]
"""
import sys

import numpy as np

CLOSES = np.array([0.30, 0.50, 0.60])  # the truth, the agent does not see it
STEPS, RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000, 1000


def play(explore: float, trial: int = 0, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Every run: `trial` first tries of every version in turn, then the best mean, with probability `explore` a random one."""
    rng = np.random.default_rng(seed)
    count, mean = np.zeros((RUNS, 3)), np.zeros((RUNS, 3))
    rows, rewards, choices = np.arange(RUNS), [], []
    for step in range(STEPS):
        best = mean.argmax(axis=1)  # equal means: the first version
        choice = np.where(rng.random(RUNS) < explore, rng.integers(0, 3, RUNS), best)
        if step < 3 * trial:
            choice = np.full(RUNS, step % 3)
        reward = (rng.random(RUNS) < CLOSES[choice]).astype(float)
        count[rows, choice] += 1
        mean[rows, choice] += (reward - mean[rows, choice]) / count[rows, choice]
        rewards.append(reward)
        choices.append(choice)
    return np.array(rewards), np.array(choices)


print(f"{RUNS} runs, {STEPS} tickets each. Always the best version: {STEPS * 0.6:.0f} closed")
print(f"{'strategy':<26}{'closed':>8}{'± runs':>8}{'best version at the end':>26}")
for name, explore, trial in (("always random", 1, 0), ("greedy", 0, 0), ("10 tries each, then best", 0, 10), ("30 tries each, then best", 0, 30),
                             ("explore 1%", 0.01, 0), ("explore 10%", 0.1, 0), ("explore 30%", 0.3, 0)):
    rewards, choices = play(explore, trial)
    closed = rewards.sum(axis=0)
    print(f"{name:<26}{closed.mean():>8.0f}{closed.std():>8.0f}{(choices[-STEPS // 10:] == 2).mean():>25.0%}")
