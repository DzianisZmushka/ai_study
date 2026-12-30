import torch


def lens(vectors: list[torch.Tensor], norm, table: torch.Tensor, position: int = -1) -> list[torch.Tensor]:
    return [(norm(x[position]) @ table.T).softmax(-1) for x in vectors]


def rank(probabilities: torch.Tensor, token: int) -> int:
    return int((probabilities > probabilities[token]).sum()) + 1


def settled(ranks: list[int]) -> int | None:
    answer = None
    for i in reversed(range(len(ranks))):
        if ranks[i] != 1:
            break
        answer = i
    return answer


def induction(look: torch.Tensor, ids: list[int]) -> list[float]:
    pairs, last = [], {}
    for i, token in enumerate(ids):
        if token in last:
            pairs.append((i, last[token] + 1))
        last[token] = i
    if not pairs:
        raise ValueError("no repeated tokens")
    rows, columns = map(list, zip(*pairs))
    return look[:, rows, columns].mean(dim=1).tolist()
