"""A robot in a warehouse: a cheap parcel is near, an expensive one is far. About 10 seconds.

Usage: uv run python R8/1/grid.py
"""
import numpy as np

MAP = ["1.S....",  # S start, # shelf, 1 and 5 parcels: the episode ends there
       ".#.##..",
       "...#..5"]
MOVES = {"←": (0, -1), "→": (0, 1), "↑": (-1, 0), "↓": (1, 0)}
ARROWS = list(MOVES)
CELLS = [(r, c) for r in range(3) for c in range(7) if MAP[r][c] != "#"]
START = (0, 2)


def step(cell: tuple, move: str) -> tuple[tuple, float, bool]:
    """The rules of the world: a new cell, a reward, is it the end."""
    r, c = cell[0] + MOVES[move][0], cell[1] + MOVES[move][1]
    if not (0 <= r < 3 and 0 <= c < 7) or MAP[r][c] == "#":
        r, c = cell  # a wall: the robot stays
    reward = float(MAP[r][c]) if MAP[r][c].isdigit() else 0.0
    return (r, c), reward, reward > 0


def best_policy(gamma: float) -> dict:
    """The rules are known: repeat value = max(reward + gamma * value of the next cell) until it stops changing."""
    value = dict.fromkeys(CELLS, 0.0)
    for _ in range(100):
        value = {s: 0.0 if MAP[s[0]][s[1]].isdigit() else max(r + gamma * value[n] * (not end) for n, r, end in (step(s, m) for m in ARROWS)) for s in CELLS}
    return {s: max(ARROWS, key=lambda m: (lambda n, r, end: r + gamma * value[n] * (not end))(*step(s, m))) for s in CELLS} | {"value": value[START]}


def learn(gamma: float, explore: float, seed: int, episodes: int = 300) -> float:
    """The rules are unknown: a table of mean returns for every pair of a cell and a move, as in the bandit."""
    rng = np.random.default_rng(seed)
    mean = {(s, m): 0.0 for s in CELLS for m in ARROWS}
    count = dict.fromkeys(mean, 0)

    def episode(explore: float) -> tuple[list, float]:
        cell, path = START, []
        for _ in range(60):
            top = max(mean[cell, m] for m in ARROWS)
            best = [m for m in ARROWS if mean[cell, m] == top]  # equal means: any of them
            move = ARROWS[rng.integers(4)] if rng.random() < explore else best[rng.integers(len(best))]
            new, reward, end = step(cell, move)
            path.append((cell, move, reward))
            cell = new
            if end:
                break
        return path, path[-1][2]

    for _ in range(episodes):
        total = 0.0
        for cell, move, reward in reversed(episode(explore)[0]):
            total = reward + gamma * total
            count[cell, move] += 1
            mean[cell, move] += (total - mean[cell, move]) / count[cell, move]
    return episode(0.0)[1]


if __name__ == "__main__":
    for gamma in (0.5, 0.65, 0.7, 0.9, 0.99):
        policy = best_policy(gamma)
        print(f"\ngamma {gamma}: value of the start {policy['value']:.2f}")
        for r in range(3):
            print("   ", " ".join(MAP[r][c] if MAP[r][c] in "15#" else policy[r, c] for c in range(7)))
    print("\ngamma 0.9, the rules are unknown, 100 runs of 300 episodes: which parcel does the learned policy take?")
    for explore in (0, 0.1, 0.3):
        ends = [learn(0.9, explore, seed) for seed in range(100)]
        print(f"  explore {explore:<4} the far one {ends.count(5.0):>3}   the near one {ends.count(1.0):>3}   lost {ends.count(0.0):>3}")
