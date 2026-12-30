"""Ask the running stack. Usage: uv run python ask.py "какая гарантия на Verde Pro" """
import json
import sys
import time
import urllib.error
import urllib.request

body = json.dumps({"question": sys.argv[1]}).encode()
request = urllib.request.Request("http://127.0.0.1:8010/ask", body, {"content-type": "application/json"})
started = time.perf_counter()
try:
    with urllib.request.urlopen(request, timeout=180) as reply:
        answer = json.load(reply)
    print(answer["answer"], "\nисточники:", ", ".join(answer["sources"]))
except urllib.error.HTTPError as error:
    print(error.code, error.read().decode())
except OSError as error:
    print("сервис не отвечает:", error)
print(f"{time.perf_counter() - started:.1f} с")
