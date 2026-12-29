"""AI wrote this chat class. Users say: "the bot does not remember its own words".

Example: the bot offers options 1, 2, 3; the user writes "the second one"; the bot asks "which one?".
send(messages) sends a list of messages to the model and returns the text of the answer.
"""
from collections.abc import Callable


class Chat:
    def __init__(self, send: Callable[[list[dict]], str], rules: str):
        self.send = send
        self.messages = [{"role": "system", "content": rules}]

    def say(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        return self.send(self.messages)
