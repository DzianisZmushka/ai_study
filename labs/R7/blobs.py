"""Where Ollama keeps the file of a model. Read only."""
import json
import os
from pathlib import Path

from common.llm import resolve_model

MODELS = Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama" / "models")


def find(name: str, layer: str = "model") -> Path:
    """name: a role from stack.json ("main") or a tag ("qwen3.5:2b"). layer: model, projector (vision) or draft."""
    title, _, tag = resolve_model(name).partition(":")
    manifest = MODELS / "manifests" / "registry.ollama.ai" / "library" / title / (tag or "latest")
    if not manifest.exists():
        raise FileNotFoundError(f"no {manifest}: run `ollama pull {title}:{tag or 'latest'}`, or set OLLAMA_MODELS")
    for item in json.loads(manifest.read_text(encoding="utf-8"))["layers"]:
        if item["mediaType"].endswith("image." + layer):
            return MODELS / "blobs" / item["digest"].replace(":", "-")
    raise FileNotFoundError(f"{name} has no layer {layer}")
