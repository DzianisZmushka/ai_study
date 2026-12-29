from collections.abc import Callable


class Chat:
    def __init__(self, send: Callable[[list[dict]], str], rules: str):
        self.send = send
        self.messages = [{"role": "system", "content": rules}]

    def say(self, text: str) -> str:
        request = [*self.messages, {"role": "user", "content": text}]
        answer = self.send(request)
        # The model keeps nothing between calls: its own answers must be sent back too.
        # History changes only after success, so a failed call can be repeated safely.
        self.messages = [*request, {"role": "assistant", "content": answer}]
        return answer
