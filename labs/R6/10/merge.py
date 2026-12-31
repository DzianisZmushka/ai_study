"""Base + adapter → one folder with ordinary weights in 16 bits.

  uv run --group finetune python R6/10/merge.py R6/4/adapter R6/10/merged
"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R6 import tune  # noqa: E402

adapter, out = sys.argv[1], sys.argv[2]
tokenizer, model = tune.load_model(sys.argv[3] if len(sys.argv) > 3 else tune.NAME, adapter)
model.merge_and_unload().to(torch.float16).save_pretrained(out)
tokenizer.save_pretrained(out)
print(sorted((p.name, round(p.stat().st_size / 1e6)) for p in Path(out).iterdir()))
