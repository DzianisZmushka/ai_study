"""Runs the agent of E8.3 on the tasks of world.py. Used by the scripts of the lessons."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from common.llm import call  # noqa: E402
from world import SCHEMAS, SYSTEM, TASKS, World, is_done  # noqa: E402, F401


def load(number: int):
    """Your task.py of the lesson E8.<number>."""
    spec = importlib.util.spec_from_file_location(f"task{number}", HERE / str(number) / "task.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def model(role: str, schemas: list[dict], usage: list | None = None):
    """call(messages) for run_agent. usage collects (prompt tokens, answer tokens) of every call."""
    def ask(messages: list[dict]) -> dict:
        response = call(messages, role, tools=schemas, temperature=0, max_tokens=500)
        if usage is not None:
            usage.append((response.usage.prompt_tokens, response.usage.completion_tokens))
        message = response.choices[0].message
        result = {"role": "assistant", "content": message.content}
        if message.tool_calls:
            result["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
                                    for c in message.tool_calls]
        return result

    return ask


def path(messages: list[dict]) -> list[str]:
    """What the agent did: get_order({"order_id": 1040})"""
    return [f"{c['function']['name']}({c['function']['arguments']})" for m in messages for c in m.get("tool_calls") or []]
