NS = 1_000_000_000


def summary(stats: dict) -> dict:
    # Each count is divided by the time of its own phase, not by the total time.
    return {
        "read_tps": round(stats["prompt_eval_count"] / (stats["prompt_eval_duration"] / NS), 1),
        "write_tps": round(stats["eval_count"] / (stats["eval_duration"] / NS), 1),
        "total_s": round(stats["total_duration"] / NS, 1),
    }
