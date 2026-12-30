"""Sizes from config.json for all saved models. Usage: uv run python R4/9/show.py [solution]"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task", HERE / f"{sys.argv[1] if len(sys.argv) > 1 else 'task'}.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)

print(f"{'model':<14}{'layers':>7}{'C':>6}{'heads':>6}{'kv':>4}{'d':>5}{'F':>7}{'V':>8}{'weights, bn':>13}{'cache, KB/token':>17}{'32k tokens, GB':>16}")
for file in sorted((HERE / "configs").glob("*.json")):
    raw = json.loads(file.read_text(encoding="utf-8"))
    c = task.text(raw)
    try:
        count = f"{task.params(raw) / 1e9:.3f}"
    except ValueError:
        count = "experts"
    window = "sliding_attention" in (c.get("layer_types") or [])  # such layers keep only the last tokens, our formula is not for them
    cache = [f"{task.cache_bytes(raw, n) / unit:.{digits}f}" if not window else "-" for n, unit, digits in ((1, 1024, 0), (32768, 2**30, 2))]
    d = c.get("head_dim") or c["hidden_size"] // c["num_attention_heads"]
    print(f"{file.stem:<14}{c['num_hidden_layers']:>7}{c['hidden_size']:>6}{c['num_attention_heads']:>6}{c['num_key_value_heads']:>4}{d:>5}"
          f"{c['intermediate_size']:>7}{c['vocab_size']:>8}{count:>13}{cache[0]:>17}{cache[1]:>16}")
