"""The loop of an agent, without a framework. AI's version forgets the answers of the tools, dies of one wrong argument
and may work for ever. Fix it.

run_agent(messages, tools, call, max_steps=8) → {"answer": str, "messages": list, "steps": int, "stopped": str}
- messages is the beginning of the conversation. It must not be changed: work with a copy; the result has all the messages;
- call(messages) asks the model: {"role": "assistant", "content": str or None, "tool_calls": [...] or absent}. A tool call is
  {"id": "c1", "type": "function", "function": {"name": "get_order", "arguments": "{\\"order_id\\": 1040}"}}, arguments is JSON text;
- the message of the model is added to the conversation, then for EVERY its tool call, in order, a message
  {"role": "tool", "tool_call_id": id, "content": JSON text of the result, Russian letters as they are};
- a step is one call of the model. No tool calls: this is the answer, stopped="done";
- unknown tool, arguments that are not a JSON object, a tool that raised an exception: the model gets {"error": "..."} as the
  result of this tool (with the names of the tools for an unknown one; the type and the text of the exception), the loop goes on;
- after max_steps the model is not called any more: answer="", stopped="steps";
- the model asks for the same tool with the same arguments (compared as objects, not as text) the third time: this call
  is not executed, stopped="loop", answer="", the loop ends; the calls standing before it in the same message are done.
"""
import json
from collections.abc import Callable


def run_agent(messages: list[dict], tools: dict[str, Callable], call: Callable[[list[dict]], dict], max_steps: int = 8) -> dict:
    steps = 0
    while True:
        message = call(messages)
        steps += 1
        if not message.get("tool_calls"):
            return {"answer": message["content"], "messages": messages, "steps": steps, "stopped": "done"}
        tool_call = message["tool_calls"][0]
        function = tool_call["function"]
        result = tools[function["name"]](**json.loads(function["arguments"]))
        messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": str(result)})
