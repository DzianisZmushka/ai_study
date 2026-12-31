"""Break the chat template on purpose: the same trained model gets the same 60 messages in four different wrappers.

  uv run python R6/10/template.py            # needs the model `repairs` in Ollama
`raw: true` tells Ollama to send the string as it is, without any template.
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from R6.repairs import SHORT, load, score  # noqa: E402

URL = "http://localhost:11434/api/generate"
CHAT = "<|im_start|>system\n{s}<|im_end|>\n<|im_start|>user\n{u}<|im_end|>\n<|im_start|>assistant\n"
WRAPPERS = {
    "as in training": CHAT + "<think>\n\n</think>\n\n",
    "no empty think block": CHAT,
    "no system message": CHAT.split("<|im_end|>\n", 1)[1] + "<think>\n\n</think>\n\n",
    "no markup at all": "{s}\n{u}\n",
}


def complete(prompt: str, model: str) -> str:
    body = {"model": model, "prompt": prompt, "raw": True, "stream": False, "options": {"temperature": 0, "num_predict": 40}}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=300) as reply:
        return json.load(reply)["response"]


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "repairs"
    rows = load("test")
    for name, wrapper in WRAPPERS.items():
        answers = [complete(wrapper.replace("{s}", SHORT).replace("{u}", row["text"]), model) for row in rows]
        print(f"{name:<22}", score(rows, answers), flush=True)
        for answer in answers[:3]:
            print("   ", json.dumps(answer, ensure_ascii=False))
