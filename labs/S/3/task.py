"""AI wrote this helper. It works on the author's PC with a cloud API and fails with Ollama.

There are three mistakes. Fix them so that the provider is chosen only by the profile.
"""
import os

from openai import OpenAI


def client_args(profile: dict) -> dict:
    return {
        "base_url": profile["base_url"].removesuffix("/v1"),
        "api_key": os.environ.get(profile.get("api_key_env", "")),
    }


def request_args(profile: dict, prompt: str) -> dict:
    return {
        "model": "gpt-5-mini",
        "messages": [{"role": "user", "content": prompt}],
        **profile.get("extra", {}),
    }


def ask(profile: dict, prompt: str) -> str:
    client = OpenAI(**client_args(profile))
    response = client.chat.completions.create(**request_args(profile, prompt))
    return response.choices[0].message.content
