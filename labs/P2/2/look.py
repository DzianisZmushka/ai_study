"""What is in the folder of the company: problems, sizes and one document as the system sees it. No model.

Usage: uv run python P2/2/look.py [file]
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from parts import HERE, READERS, load  # noqa: E402

result = load("P2", 2).load_corpus(HERE / "docs", READERS)
docs = {d["name"]: d for d in result["docs"]}
if sys.argv[1:]:
    print(docs[sys.argv[1]]["text"])
    raise SystemExit
print(f"документов {len(docs)}, знаков {sum(len(d['text']) for d in docs.values())}, заменены новыми {sum(bool(d['replaced_by']) for d in docs.values())}")
print("доступ:", dict(Counter(d["access"] or "никому" for d in docs.values()).most_common()))
print("\nпроблемы:")
for name, reason in result["problems"]:
    print(f"  {name}: {reason}")
