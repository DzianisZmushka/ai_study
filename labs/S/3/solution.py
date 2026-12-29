import os

from openai import OpenAI


def client_args(profile: dict) -> dict:
    env = profile.get("api_key_env")
    return {
        "base_url": profile["base_url"],  # the client adds /chat/completions, so /v1 must stay
        "api_key": os.environ[env] if env else "ollama",  # Ollama ignores it, the client requires it
    }


def request_args(profile: dict, prompt: str) -> dict:
    return {
        "model": profile["model"],
        "messages": [{"role": "user", "content": prompt}],
        **profile.get("extra", {}),
    }


def ask(profile: dict, prompt: str) -> str:
    client = OpenAI(**client_args(profile))
    response = client.chat.completions.create(**request_args(profile, prompt))
    return response.choices[0].message.content
