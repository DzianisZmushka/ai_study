import re
from collections import Counter

SPLIT = re.compile(r" ?\w+| ?[^\w\s]+|\s+")


def merge(ids: list[int], pair: tuple[int, int], new: int) -> list[int]:
    result, i = [], 0
    while i < len(ids):
        if tuple(ids[i : i + 2]) == pair:
            result.append(new)
            i += 2
        else:
            result.append(ids[i])
            i += 1
    return result


def train(text: str, size: int) -> list[tuple[int, int]]:
    words = Counter(SPLIT.findall(text))  # one copy of a word and how many times it is met
    pieces = [(list(p.encode()), n) for p, n in words.items()]
    merges = []
    for new in range(256, size):
        pairs = Counter()
        for ids, n in pieces:
            for pair in zip(ids, ids[1:]):
                pairs[pair] += n
        if not pairs or max(pairs.values()) < 2:
            break
        best = min(pairs, key=lambda p: (-pairs[p], p))
        merges.append(best)
        pieces = [(merge(ids, best, new), n) for ids, n in pieces]
    return merges


def encode(text: str, merges: list[tuple[int, int]]) -> list[int]:
    number = {pair: 256 + i for i, pair in enumerate(merges)}
    result = []
    for piece in SPLIT.findall(text):
        ids = list(piece.encode())
        while len(ids) > 1:
            first = min(zip(ids, ids[1:]), key=lambda pair: number.get(pair, float("inf")))  # learned earlier than the others
            if first not in number:
                break
            ids = merge(ids, first, number[first])
        result += ids
    return result


def decode(ids: list[int], merges: list[tuple[int, int]]) -> str:
    table = {i: bytes([i]) for i in range(256)}
    for i, (left, right) in enumerate(merges):
        table[256 + i] = table[left] + table[right]
    return b"".join(table[i] for i in ids).decode(errors="replace")  # a letter may be split between tokens: join the bytes first
