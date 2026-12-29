"""AI wrote a report on model calls. The numbers look good, the bill and the complaints do not. Fix it.

Each row of the log is one call:
    {"ok": True, "tokens_in": 800, "tokens_out": 100, "seconds": 1.2}
A failed call (ok=False) also costs money if tokens were spent.

report must return:
- cost: dollars for all calls; prices are per 1 million tokens, separate for input and output;
- cost_per_success: cost divided by the number of successful calls, None if there were none;
- p50, p95: seconds; sort all calls by time and take number ceil(0.50 * n) and ceil(0.95 * n), counting from 1.
"""


def report(rows: list[dict], price_in: float, price_out: float) -> dict:
    good = [r for r in rows if r["ok"]]
    tokens = sum(r["tokens_in"] + r["tokens_out"] for r in good)
    average = sum(r["seconds"] for r in good) / len(good)
    cost = tokens * price_in / 1_000_000
    return {"cost": cost, "cost_per_success": cost / len(good), "p50": average, "p95": average}
