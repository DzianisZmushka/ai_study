"""Your own BPE tokenizer over bytes. AI wrote it. English works, Russian breaks, and the same word gets different tokens.

Tokens 0…255 are bytes. Every merge makes a new token: merge number 0 is token 256, number 1 is token 257 and so on.
A text is first cut into pieces with SPLIT (a word with the space before it, punctuation, spaces), nothing is merged across pieces.

merge(ids, pair, new): the list ids where every `pair` of neighbours is replaced by `new`, from left to right: a a a → X a.
train(text, size): the list of merges [(left, right), …] for a vocabulary of `size` tokens (size - 256 merges).
  Every step takes the most frequent pair of neighbours in all the pieces. Equal counts: the smaller pair (as Python compares
  tuples). Stops earlier if the most frequent pair is met once or there are no pairs.
encode(text, merges): list of tokens. In every piece merges are applied in the order they were LEARNED.
decode(ids, merges): the text. Bytes that are not valid UTF-8 give «�» and never an exception.
"""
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
    pieces = [list(p.encode()) for p in set(SPLIT.findall(text))]
    merges = []
    for new in range(256, size):
        pairs = Counter()
        for ids in pieces:
            pairs.update(zip(ids, ids[1:]))
        if not pairs or max(pairs.values()) < 2:
            break
        best = min(pairs, key=lambda p: (-pairs[p], p))
        merges.append(best)
        pieces = [merge(ids, best, new) for ids in pieces]
    return merges


def encode(text: str, merges: list[tuple[int, int]]) -> list[int]:
    number = {pair: 256 + i for i, pair in enumerate(merges)}
    result = []
    for piece in SPLIT.findall(text):
        ids, i = list(piece.encode()), 0
        while i < len(ids) - 1:
            pair = (ids[i], ids[i + 1])
            if pair in number:
                ids[i : i + 2] = [number[pair]]
                i = 0
            else:
                i += 1
        result += ids
    return result


def decode(ids: list[int], merges: list[tuple[int, int]]) -> str:
    table = {i: bytes([i]) for i in range(256)}
    for i, (left, right) in enumerate(merges):
        table[256 + i] = table[left] + table[right]
    return "".join(table[i].decode(errors="replace") for i in ids)
