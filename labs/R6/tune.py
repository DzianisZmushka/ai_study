"""LoRA training on a CPU without hidden parts: templates, the mask, the loop, answers. Used by the scripts of R6.4–R6.10.

Needs two packages that the course does not install by default:
  uv run --group finetune python R6/4/train_cpu.py
"""
import re
import time

import torch
from torch.nn import functional as F

from R6.repairs import messages

NAME = "Qwen/Qwen3-0.6B"
IGNORE = -100


def load_model(name: str = NAME, adapter: str = ""):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(name)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32)
    if adapter:
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, adapter)
    return tokenizer, model


def add_lora(model, rank: int = 8, alpha: int = 16):
    from peft import LoraConfig, get_peft_model

    return get_peft_model(model, LoraConfig(
        r=rank, lora_alpha=alpha, target_modules=["q_proj", "k_proj", "v_proj", "o_proj"], task_type="CAUSAL_LM"))


def prompt_text(tokenizer, chat: list[dict]) -> str:
    return tokenizer.apply_chat_template(chat, tokenize=False, add_generation_prompt=True, enable_thinking=False)


def encode(tokenizer, row: dict) -> tuple[list[int], list[int]]:
    """(ids, labels): the prompt is closed with IGNORE, the answer and <|im_end|> are open."""
    prompt = tokenizer(prompt_text(tokenizer, messages(row["text"])), add_special_tokens=False).input_ids
    answer = tokenizer(row["card"] + "<|im_end|>", add_special_tokens=False).input_ids
    return prompt + answer, [IGNORE] * len(prompt) + answer


def pad(pairs: list[tuple[list[int], list[int]]], filler: int):
    longest = max(len(ids) for ids, _ in pairs)
    ids = torch.tensor([i + [filler] * (longest - len(i)) for i, _ in pairs])
    labels = torch.tensor([y + [IGNORE] * (longest - len(y)) for _, y in pairs])
    mask = torch.tensor([[1] * len(i) + [0] * (longest - len(i)) for i, _ in pairs])
    return ids, labels, mask


def loss_of(model, batch) -> torch.Tensor:
    """Cross-entropy of the answer tokens only. The big output layer works only at these places: it saves time."""
    ids, labels, mask = batch
    inner = model.get_base_model() if hasattr(model, "get_base_model") else model
    hidden = inner.model(input_ids=ids, attention_mask=mask, use_cache=False).last_hidden_state
    places = labels[:, 1:] != IGNORE  # the place t predicts the token t + 1
    return F.cross_entropy(inner.lm_head(hidden[:, :-1][places]), labels[:, 1:][places])


@torch.no_grad()
def val_loss(model, pairs, filler: int, size: int = 16) -> float:
    total, tokens = 0.0, 0
    for i in range(0, len(pairs), size):
        batch = pad(pairs[i : i + size], filler)
        count = int((batch[1] != IGNORE).sum())
        total, tokens = total + loss_of(model, batch).item() * count, tokens + count
    return total / tokens


def train(model, tokenizer, rows, val, lr=2e-4, epochs=2, size=8, seed=0, watch=15, stop=0, on_watch=None) -> list[dict]:
    """AdamW, 5 steps of warmup, then a straight line down to zero. Returns a history of steps."""
    torch.manual_seed(seed)
    pairs, checks = [encode(tokenizer, r) for r in rows], [encode(tokenizer, r) for r in val]
    weights = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(weights, lr=lr, weight_decay=0.01)
    steps = epochs * (len(pairs) // size)
    history, started, step = [], time.time(), 0
    for _ in range(epochs):
        order = torch.randperm(len(pairs)).tolist()
        for i in range(0, len(pairs) - size + 1, size):
            for group in optimizer.param_groups:
                group["lr"] = lr * min((step + 1) / 5, 1 - step / steps)
            loss = loss_of(model, pad([pairs[j] for j in order[i : i + size]], tokenizer.pad_token_id))
            optimizer.zero_grad()
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(weights, 1.0).item()
            optimizer.step()
            step += 1
            line = {"step": step, "loss": round(loss.item(), 4), "norm": round(norm, 2), "seconds": round(time.time() - started)}
            if step % watch == 0 or step == steps or step == 1:
                line["val"] = round(val_loss(model, checks, tokenizer.pad_token_id), 4)
                if on_watch:
                    line["watch"] = on_watch(step)
            history.append(line)
            print(line, flush=True)
            if step == stop:
                return history
    return history


@torch.no_grad()
def answer(model, tokenizer, chats: list[list[dict]], limit: int = 24, size: int = 10) -> list[str]:
    """Greedy answers in batches. Padding goes to the left, otherwise a model continues the filler."""
    tokenizer.padding_side, out = "left", []
    for i in range(0, len(chats), size):
        batch = tokenizer([prompt_text(tokenizer, c) for c in chats[i : i + size]], return_tensors="pt", padding=True,
                          add_special_tokens=False)
        ids = model.generate(**batch, max_new_tokens=limit, do_sample=False, temperature=None, top_p=None, top_k=None)
        out += tokenizer.batch_decode(ids[:, batch["input_ids"].shape[1] :], skip_special_tokens=True)
    return [text.strip() for text in out]


def side_right(row: dict, text: str) -> bool:
    return re.search(row["right"], text, re.IGNORECASE if "СОЛНЦЕ" not in row["right"] else 0) is not None
