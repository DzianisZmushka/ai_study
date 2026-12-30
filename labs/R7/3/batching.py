"""Static and continuous batching on the same requests, then two ways to give out the memory. No model, one second.

One step of the server writes one token for everybody who has a place. Usage: uv run python R7/3/batching.py
"""
import random
import statistics


def lengths(count: int, seed: int) -> list[int]:
    """Answers in tokens: many short ones and a few very long ones, as in a real chat. The numbers are invented."""
    rng = random.Random(seed)
    return [min(1500, max(5, round(rng.lognormvariate(4.6, 1.0)))) for _ in range(count)]


def serve(jobs: list[tuple[int, int]], places: int, continuous: bool) -> dict:
    """jobs: (step of arrival, tokens to write), in the order of arrival."""
    queue, active, now, busy, waits = list(jobs), [], 0, 0, []
    while queue or active:
        if continuous or not active:  # static: nobody gets in until the last one has finished
            while queue and len(active) < places and queue[0][0] <= now:
                arrived, tokens = queue.pop(0)
                waits.append(now - arrived)
                active.append(tokens)
        now += 1
        busy += len(active)
        active = [left - 1 for left in active if left > 1]
    waits.sort()
    return {"steps": now, "used": busy / (now * places), "p50": statistics.median(waits), "p95": waits[int(len(waits) * 0.95)]}


if __name__ == "__main__":
    tokens = lengths(400, seed=0)
    ordered = sorted(tokens)
    print(f"400 answers, tokens: median {ordered[200]}, mean {sum(tokens) / 400:.0f}, p95 {ordered[380]}, longest {ordered[-1]}")
    print(f"\n{'arrival':<26}{'places':>7}{'batching':>12}{'steps':>8}{'places busy':>13}{'wait p50':>10}{'p95':>7}")
    rng, clock, flow = random.Random(1), 0.0, []
    for t in tokens:
        clock += rng.expovariate(1 / 40)
        flow.append((int(clock), t))
    for label, jobs in (("all at once", [(0, t) for t in tokens]), ("one per 40 steps", flow)):
        for places in (4, 8, 32):
            for continuous in (False, True):
                r = serve(jobs, places, continuous)
                print(f"{label:<26}{places:>7}{'continuous' if continuous else 'static':>12}{r['steps']:>8}{r['used']:>13.0%}{r['p50']:>10.0f}{r['p95']:>7.0f}")
    same = serve([(0, 150)] * 400, 8, False)["steps"], serve([(0, 150)] * 400, 8, True)["steps"]
    print(f"\nequal answers of 150 tokens, 8 places: static {same[0]} steps, continuous {same[1]}")

    token, free, window, page = 131_072, 15e9, 8192, 16  # Mistral-7B: bytes per token (R4.9); a card of 24 GB
    rng = random.Random(2)
    dialogs = [min(window, round(rng.lognormvariate(7.1, 0.7))) for _ in range(5000)]
    reserved = int(free // (window * token))
    used, paged = 0, 0
    for tokens_ in dialogs:
        need = -(-tokens_ // page) * page * token
        if used + need > free:
            break
        used, paged = used + need, paged + 1
    print(f"\ndialogs of {statistics.mean(dialogs):.0f} tokens on average, window {window}: reserved windows {reserved}, pages of {page} tokens {paged}")
