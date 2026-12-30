"""What is inside a model file. Read only, a few seconds.

Usage: uv run python R7/2/show.py main main_q4             your task.py, roles or tags from `ollama list`
       uv run python R7/2/show.py solution main main_q4    the reference
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from R7.blobs import find  # noqa: E402

args = sys.argv[1:]
name = "solution" if "solution" in args else "task"
spec = importlib.util.spec_from_file_location("task", HERE / f"{name}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

for role in [a for a in args if a != "solution"] or ["main"]:
    path = find(role)
    model = task.read(path)
    tensors, meta = model["tensors"], model["meta"]
    print(f"\n{role}: {path.name[:19]}…, {path.stat().st_size} bytes, version {model['version']}, {len(meta)} pairs, {len(tensors)} tensors")
    arch = meta["general.architecture"]
    for key in ("general.architecture", "general.file_type", f"{arch}.block_count", f"{arch}.context_length", f"{arch}.embedding_length"):
        print(f"  {key} = {meta[key]}")
    print(f"  tokens: {len(meta['tokenizer.ggml.tokens'])}, chat template: {len(meta.get('tokenizer.chat_template', ''))} characters")
    ends = [t["start"] + t["bytes"] for t in tensors]
    print(f"  the header ends before {tensors[0]['start']}, the last tensor ends at {max(ends)}: "
          + ("exactly the end of the file" if max(ends) == path.stat().st_size else f"{path.stat().st_size - max(ends)} bytes are left"))
    total = weights = 0
    print(f"  {'type':<6}{'tensors':>8}{'weights, m':>12}{'MB':>8}{'bits each':>11}   which")
    for kind in sorted({t["type"] for t in tensors}):
        part = [t for t in tensors if t["type"] == kind]
        count, volume = sum(int(np.prod(t["shape"])) for t in part), sum(t["bytes"] for t in part)
        total, weights = total + volume, weights + count
        names = sorted({t["name"].removesuffix(".weight").split(".")[-1] for t in part})
        print(f"  {kind:<6}{len(part):>8}{count / 1e6:>12.1f}{volume / 1e6:>8.0f}{volume * 8 / count:>11.2f}   {', '.join(names)[:100]}")
    print(f"  all   {len(tensors):>8}{weights / 1e6:>12.1f}{total / 1e6:>8.0f}{total * 8 / weights:>11.2f}")
    block = next((t for t in tensors if t["type"] == "Q8_0" and "ffn_down" in t["name"]), None)
    if block:
        raw = np.memmap(path, mode="r", offset=block["start"], shape=(34,), dtype=np.uint8).tobytes()
        scale, codes = np.frombuffer(raw[:2], "<f2")[0], np.frombuffer(raw[2:], np.int8)
        print(f"  first block of {block['name']}: scale {scale:.6f}, codes {codes[:8].tolist()} …")
        print(f"  weights = scale × codes: {[round(float(scale) * int(c), 4) for c in codes[:4]]} …")
