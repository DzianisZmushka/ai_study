"""REINFORCE in a corridor and its typical bugs. From half a minute to two.

Seven cells, the start is in the middle. The right end +1, the left end −1, every step −0.05, 20 steps at most.
Usage: uv run python R8/2/corridor.py
"""
import torch
from torch.nn import functional as F

torch.set_num_threads(1)
END, START, LIMIT, GAMMA = 6, 3, 20, 0.95


def play(logits: torch.Tensor, episodes: int) -> tuple[torch.Tensor, ...]:
    """cells, moves (0 left, 1 right), rewards, alive: all (episodes, LIMIT). alive is 0 after the end of an episode."""
    cell, on, history = torch.full((episodes,), START), torch.ones(episodes), []
    for _ in range(LIMIT):
        move = torch.multinomial(F.softmax(logits[cell], dim=1), 1)[:, 0]
        new = cell + 2 * move - 1
        reward = on * (-0.05 + (new == END).float() - (new == 0).float())
        history.append((cell, move, reward, on))
        on = on * ((new != END) & (new != 0)).float()
        cell = torch.where(on > 0, new, cell)
    return tuple(torch.stack(column, dim=1) for column in zip(*history))


def returns(rewards: torch.Tensor, gamma: float) -> torch.Tensor:
    """What is still ahead: G[t] = r[t] + gamma * G[t + 1]."""
    result, total = torch.zeros_like(rewards), torch.zeros(len(rewards))
    for t in reversed(range(rewards.shape[1])):
        total = rewards[:, t] + gamma * total
        result[:, t] = total
    return result


def train(bug: str, seed: int, updates: int = 100) -> tuple[float, float]:
    torch.manual_seed(seed)
    logits, value = torch.zeros(7, 2, requires_grad=True), torch.zeros(7, requires_grad=True)
    optimizer = torch.optim.Adam([logits, value], lr=0.05)
    for _ in range(updates):
        with torch.no_grad():
            cells, moves, rewards, alive = play(logits, 16)
        ahead = returns(rewards.flip(1), GAMMA).flip(1) if bug == "past" else returns(rewards, GAMMA)
        baseline = torch.zeros_like(ahead) if bug == "no baseline" else value[cells]
        advantage = ahead - (baseline if bug == "no detach" else baseline.detach())
        logp = F.log_softmax(logits[cells], dim=2).gather(2, moves[..., None])[..., 0]
        loss = -(logp * advantage * alive).sum() / alive.sum()
        if bug == "sign":
            loss = -loss
        loss = loss + 0.5 * ((ahead - value[cells]) ** 2 * alive).sum() / alive.sum()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        return play(logits, 500)[2].sum(dim=1).mean().item(), value[START].item()


if __name__ == "__main__":
    print("the best possible return: 0.85 (3 steps). 10 runs of 100 updates, 16 episodes in each")
    for bug in ("none", "no baseline", "sign", "past", "no detach"):
        ends, values = map(torch.tensor, zip(*[train(bug, seed) for seed in range(10)]))
        print(f"  bug: {bug:<12} return {ends.mean():>6.2f}   worst {ends.min():>6.2f}   best {ends.max():>6.2f}   value of the start {values.mean():>5.2f}")
