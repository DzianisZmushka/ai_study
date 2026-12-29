"""Show the next-token options. Usage: uv run python E1/3/peek.py "ваш вопрос" """
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import call  # noqa: E402

question = sys.argv[1] if len(sys.argv) > 1 else "Назови столицу Франции одним словом."
response = call(question, temperature=0, max_tokens=8, logprobs=True, top_logprobs=4)
for step, token in enumerate(response.choices[0].logprobs.content, 1):
    options = "  ".join(f"{t.token!r} {math.exp(t.logprob):.1%}" for t in token.top_logprobs)
    print(f"{step}. выбран {token.token!r:<12} варианты: {options}")
