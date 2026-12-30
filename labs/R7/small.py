"""A small open model on plain PyTorch: SmolLM2-135M, 30 blocks, the same design as in R4.9. For the labs of R7 and R9.

The first call downloads 271 MB from Hugging Face to labs/R7/weights, after that the internet is not needed.
"""
import json
import shutil
import urllib.request
from pathlib import Path

import numpy as np
import torch
from tokenizers import Tokenizer
from torch.nn import functional as F

FOLDER = Path(__file__).resolve().parent / "weights"
SOURCE = "https://huggingface.co/HuggingFaceTB/SmolLM2-135M/resolve/main/"


def file(name: str) -> Path:
    path = FOLDER / name
    if not path.exists():
        FOLDER.mkdir(exist_ok=True)
        print(f"downloading {name}", flush=True)
        part = path.with_suffix(".part")
        with urllib.request.urlopen(SOURCE + name) as answer, part.open("wb") as out:
            shutil.copyfileobj(answer, out)
        part.rename(path)  # an interrupted download never looks like a finished one
    return path


def read_safetensors(path: Path) -> dict[str, np.ndarray]:
    """8 bytes with the size of the header, JSON header, then the numbers. bfloat16 is the upper half of float32."""
    raw = np.memmap(path, mode="r", dtype=np.uint8)
    size = int.from_bytes(raw[:8].tobytes(), "little")
    header, result = json.loads(raw[8 : 8 + size].tobytes()), {}
    for name, info in header.items():
        if name == "__metadata__":
            continue
        assert info["dtype"] == "BF16", info["dtype"]
        start, end = info["data_offsets"]
        half = np.frombuffer(raw[8 + size + start : 8 + size + end].tobytes(), dtype="<u2")
        result[name] = (half.astype("<u4") << 16).view("<f4").reshape(info["shape"])
    return result


class Model:
    """Only reading: no training, no cache. `weights` are ordinary tensors, change them as you like."""

    def __init__(self, weights: dict[str, np.ndarray] | None = None):
        self.c = json.loads(file("config.json").read_text(encoding="utf-8"))
        self.tokenizer = Tokenizer.from_file(str(file("tokenizer.json")))
        source = read_safetensors(file("model.safetensors")) if weights is None else weights
        self.w = {name.removeprefix("model."): torch.from_numpy(np.array(w)) for name, w in source.items()}

    def norm(self, x: torch.Tensor, name: str) -> torch.Tensor:
        return F.rms_norm(x, (x.shape[-1],), self.w[name], self.c["rms_norm_eps"])

    def rotate(self, x: torch.Tensor) -> torch.Tensor:  # RoPE, R4.4
        d, T = x.shape[-1], x.shape[-2]
        angle = torch.outer(torch.arange(T), 1 / self.c["rope_theta"] ** (torch.arange(0, d, 2) / d)).repeat(1, 2)
        a, b = x.chunk(2, dim=-1)
        return x * angle.cos() + torch.cat([-b, a], dim=-1) * angle.sin()

    def logits(self, x: torch.Tensor) -> torch.Tensor:
        """Turn the vector of any block into the scores of all tokens."""
        return self.norm(x, "norm.weight") @ self.w["embed_tokens.weight"].T

    @torch.no_grad()
    def run(self, ids: list[int], inside: bool = False, off: set = frozenset(), push: dict | None = None):
        """Logits, T × vocabulary. With inside=True also the vectors before every block and after the last one
        (31 tensors T × 576) and the attention of every block (30 tensors 9 × T × T).
        off: heads that keep silent, {(block, head)}. push: {block: vector} is added to the last token before the block."""
        T, H = len(ids), self.c["num_attention_heads"]
        x, vectors, looks = self.w["embed_tokens.weight"][torch.tensor(ids)], [], []
        for i in range(self.c["num_hidden_layers"]):
            if push and i in push:
                x = torch.cat([x[:-1], x[-1:] + push[i]])
            vectors.append(x)
            part = lambda name: self.w[f"layers.{i}.{name}.weight"]  # noqa: B023, E731
            y = self.norm(x, f"layers.{i}.input_layernorm.weight")
            q, k, v = [(y @ part(f"self_attn.{n}_proj").T).view(T, -1, x.shape[-1] // H).transpose(0, 1) for n in "qkv"]
            groups = H // k.shape[0]  # three heads share one key and one value
            q, k, v = self.rotate(q), self.rotate(k).repeat_interleave(groups, 0), v.repeat_interleave(groups, 0)
            if inside:
                scores = q @ k.transpose(-2, -1) / q.shape[-1] ** 0.5
                look = scores.masked_fill(~torch.ones(T, T, dtype=torch.bool).tril(), float("-inf")).softmax(-1)
                looks.append(look)
                y = look @ v
            else:
                y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
            for h in range(H):
                if (i, h) in off:
                    y[h] = 0
            x = x + y.transpose(0, 1).reshape(T, -1) @ part("self_attn.o_proj").T
            y = self.norm(x, f"layers.{i}.post_attention_layernorm.weight")
            x = x + (F.silu(y @ part("mlp.gate_proj").T) * (y @ part("mlp.up_proj").T)) @ part("mlp.down_proj").T
        logits = self.logits(x)
        return (logits, vectors + [x], looks) if inside else logits

    def loss(self, ids: list[int]) -> float:
        """Mean cross-entropy of the next token."""
        return F.cross_entropy(self.run(ids)[:-1], torch.tensor(ids[1:])).item()

    def write(self, text: str, count: int = 20) -> str:
        ids = self.tokenizer.encode(text).ids
        for _ in range(count):
            ids.append(self.run(ids)[-1].argmax().item())
        return self.tokenizer.decode(ids)
