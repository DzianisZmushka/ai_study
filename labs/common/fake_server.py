"""A tiny fake model server: shows how clients behave when a real API misbehaves."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWER = {"id": "fake", "object": "chat.completion", "created": 0, "model": "fake",
          "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "ok"}}],
          "usage": {"prompt_tokens": 10, "completion_tokens": 1, "total_tokens": 11}}


class FakeServer:
    """plan: status code for each request in order, the last one repeats. delay: seconds before each answer."""

    def __init__(self, plan=(200,), delay=0.0, retry_after=None):
        self.hits: list[float] = []
        outer, lock = self, threading.Lock()

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["content-length"]))
                with lock:
                    code = plan[min(len(outer.hits), len(plan) - 1)]
                    outer.hits.append(time.perf_counter())
                time.sleep(delay)
                body = json.dumps(ANSWER if code == 200 else {"error": {"message": f"fake {code}"}}).encode()
                try:
                    self.send_response(code)
                    self.send_header("content-type", "application/json")
                    self.send_header("content-length", str(len(body)))
                    if code == 429 and retry_after:
                        self.send_header("retry-after", str(retry_after))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # the client has already given up

            def log_message(self, *args):
                pass

        class Server(ThreadingHTTPServer):
            daemon_threads = True
            request_queue_size = 64  # many clients connect at once in E2/4/race.py

        self._server = Server(("127.0.0.1", 0), Handler)
        self.base_url = f"http://127.0.0.1:{self._server.server_port}/v1"

    def __enter__(self):
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()
