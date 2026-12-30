"""One way to call a model in all labs. The provider is chosen in labs/config.toml."""
import json
import os
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from openai import OpenAI

LABS = Path(__file__).resolve().parent.parent


@dataclass
class Profile:
    base_url: str
    model: str
    api_key_env: str = ""
    extra: dict = field(default_factory=dict)


def resolve_model(name: str) -> str:
    """Turn a role from stack.json ("main") into a model tag. Other names pass through."""
    stack = json.loads((LABS.parent / "content" / "stack.json").read_text(encoding="utf-8"))
    entry = stack["models"].get(name)
    return entry["tag"] if isinstance(entry, dict) else name


def load_profile(name: str = "") -> Profile:
    config = tomllib.loads((LABS / "config.toml").read_text(encoding="utf-8"))
    name = name or os.environ.get("LLM_PROFILE") or config["active"]
    profile = Profile(**config["profiles"][name])
    profile.model = resolve_model(profile.model)
    return profile


@lru_cache
def _client(base_url: str, key: str) -> OpenAI:
    # One client for all calls: it keeps the connection open.
    return OpenAI(base_url=base_url, api_key=key, timeout=300)


def make_client(profile: Profile) -> OpenAI:
    # Ollama ignores the key, but the client refuses to start without one.
    key = os.environ[profile.api_key_env] if profile.api_key_env else "ollama"
    return _client(profile.base_url, key)


def call(messages: str | list[dict], model: str = "", **params):
    """Send messages and return the full response object."""
    profile = load_profile()
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    return make_client(profile).chat.completions.create(
        model=resolve_model(model) if model else profile.model,
        messages=messages,
        **{**profile.extra, **params},
    )


def ask(messages: str | list[dict], model: str = "", **params) -> str:
    """Send messages and return only the text of the answer."""
    return call(messages, model, **params).choices[0].message.content or ""


def embed(texts: list[str], model: str = "embed") -> list[list[float]]:
    """Turn texts into vectors, one request for all of them. Always the local server."""
    client = make_client(load_profile("local"))
    response = client.embeddings.create(model=resolve_model(model), input=texts, encoding_format="float")
    return [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
