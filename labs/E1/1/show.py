"""Show how text is split into tokens. Usage: uv run python E1/1/show.py "ваш текст"

The first run downloads the tokenizer, after that it works offline.
"""
import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

stack = json.loads((Path(__file__).resolve().parents[3] / "content" / "stack.json").read_text(encoding="utf-8"))
tokenizer = Tokenizer.from_pretrained(stack["tokenizer"]["repo"])
for text in sys.argv[1:] or ["накладная", "invoice", "Накладная №4417 от 12.03.2025"]:
    ids = tokenizer.encode(text).ids
    print(f"{len(text)} символов, {len(ids)} токенов: {' | '.join(tokenizer.decode([i]) for i in ids)}")
