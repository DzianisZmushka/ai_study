import math


def report(rows: list[dict], price_in: float, price_out: float) -> dict:
    cost = sum(r["tokens_in"] * price_in + r["tokens_out"] * price_out for r in rows) / 1_000_000
    good = sum(r["ok"] for r in rows)
    seconds = sorted(r["seconds"] for r in rows)

    def percentile(share: float) -> float:
        return seconds[math.ceil(share * len(seconds)) - 1]

    return {"cost": cost, "cost_per_success": cost / good if good else None,
            "p50": percentile(0.50), "p95": percentile(0.95)}
