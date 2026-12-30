"""What the model really sends when it "calls a tool", and what the descriptions of the tools cost.

Usage: uv run python E8/1/look.py      under a minute
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agent import SCHEMAS, World  # noqa: E402

from common.llm import call  # noqa: E402

messages = [{"role": "user", "content": "Какой статус у заказа 1043?"}]
order = [SCHEMAS["get_order"]]
for name, tools in (("без инструментов", None), ("один инструмент", order), ("семь инструментов", list(SCHEMAS.values()))):
    response = call(messages, "main", temperature=0, max_tokens=300, **({"tools": tools} if tools else {}))
    message = response.choices[0].message
    print(f"\n== {name}: prompt {response.usage.prompt_tokens} токенов, finish_reason={response.choices[0].finish_reason}")
    print("content:", repr((message.content or "")[:300]))
    for c in message.tool_calls or []:
        print("tool_call:", c.model_dump_json())
message = call(messages, "main", temperature=0, max_tokens=300, tools=order).choices[0].message
if message.tool_calls:
    asked = message.tool_calls[0]
    result = World().get_order(**json.loads(asked.function.arguments))
    messages += [message.model_dump(exclude_none=True), {"role": "tool", "tool_call_id": asked.id, "content": json.dumps(result, ensure_ascii=False)}]
    print("\nотправили результат:", messages[-1]["content"])
    print("ответ:", call(messages, "main", temperature=0, max_tokens=300, tools=order).choices[0].message.content)
