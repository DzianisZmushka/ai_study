"""REINFORCE by hand. AI wrote it. The code runs, the policy gets worse or learns by luck.

returns(rewards, gamma) → list of floats. rewards: what the agent got after each step of one episode.
  G[t] = rewards[t] + gamma * rewards[t+1] + gamma² * rewards[t+2] + …: only this step and what comes later. No steps: [].
episode_loss(logits, actions, rewards, baseline, gamma=1.0) → one number to minimize, for one episode.
  logits: (steps, choices), actions: (steps,) numbers of the choices made, rewards: a list of floats, baseline: (steps,).
  loss = −Σ log p(action[t]) * (G[t] − baseline[t]). The gradient goes only into logits, big logits give no nan or inf.
bandit_step(logits, baseline, action, reward, lr, keep=0.9) → (new logits, new baseline). No autograd, one choice without an episode.
  logits: (choices,), it must not be changed in place. baseline and reward are floats. Gradient ascent:
  every logit += lr * (reward − baseline) * (1 for the chosen one, 0 for the others, minus its probability).
  The baseline here is the old one. After that: new baseline = keep * baseline + (1 − keep) * reward.
"""
import torch


def returns(rewards: list[float], gamma: float) -> list[float]:
    result, total = [], 0.0
    for reward in rewards:
        total = reward + gamma * total
        result.append(total)
    return result


def episode_loss(logits: torch.Tensor, actions: torch.Tensor, rewards: list[float], baseline: torch.Tensor, gamma: float = 1.0) -> torch.Tensor:
    probs = torch.softmax(logits, dim=1)
    logp = torch.log(probs[torch.arange(len(actions)), actions])
    advantage = torch.tensor(returns(rewards, gamma)) - baseline
    return (logp * advantage).sum()


def bandit_step(logits: torch.Tensor, baseline: float, action: int, reward: float, lr: float, keep: float = 0.9) -> tuple[torch.Tensor, float]:
    baseline = keep * baseline + (1 - keep) * reward
    probs = torch.softmax(logits, dim=0)
    logits[action] += lr * (reward - baseline) * (1 - probs[action])
    return logits, baseline
