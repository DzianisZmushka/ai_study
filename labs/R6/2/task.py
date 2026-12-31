"""One training example from a dialogue. AI wrote this file, the training runs and the loss goes down. The trained model
answers strangely and does not stop. Find why.

The format is the one of Qwen3 and Qwen3.5 with thinking switched off:
  <|im_start|>system\n{text}<|im_end|>\n<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{answer}<|im_end|>

prompt(chat): chat is [{"role", "content"}]. Returns the text up to the place where the answer starts,
  the empty think block included: the model gets exactly this text at work.
encode(chat, answer, to_ids): to_ids(text) gives a list of token numbers. Returns (ids, labels) of the same length.
  The prompt and the answer are encoded separately and joined. labels repeat ids for the answer and its <|im_end|>,
  everywhere else they are IGNORE.
batch(pairs, filler): pairs is a list of (ids, labels) of different lengths. Returns three int64 tensors rows × longest:
  ids (padded on the right with filler), labels (padded with IGNORE), mask (1: a real token, 0: padding).
loss(logits, labels): logits are rows × length × vocabulary. The logits at the place t predict the token t + 1.
  Returns the mean cross-entropy over the open labels.
"""
import torch
from torch.nn import functional as F

IGNORE = -100


def prompt(chat: list[dict]) -> str:
    text = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in chat)
    return text + "<|im_start|>assistant\n"


def encode(chat: list[dict], answer: str, to_ids) -> tuple[list[int], list[int]]:
    ids = to_ids(prompt(chat)) + to_ids(answer)
    return ids, list(ids)


def batch(pairs: list[tuple[list[int], list[int]]], filler: int):
    longest = max(len(ids) for ids, _ in pairs)
    ids = torch.tensor([i + [filler] * (longest - len(i)) for i, _ in pairs])
    labels = torch.tensor([y + [filler] * (longest - len(y)) for _, y in pairs])
    return ids, labels, torch.ones_like(ids)


def loss(logits: torch.Tensor, labels: torch.Tensor) -> torch.Tensor:
    return F.cross_entropy(logits.flatten(0, 1), labels.flatten(), ignore_index=IGNORE)
