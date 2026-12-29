"""AI wrote this function. The speed it reports is wrong. Find out why and fix it.

Ollama returns durations in nanoseconds:
  load_duration         reading the model from disk
  prompt_eval_duration  reading your prompt
  eval_duration         writing the answer
  total_duration        everything together
"""


def summary(stats: dict) -> dict:
    seconds = stats["total_duration"] / 1_000_000_000
    return {
        "read_tps": round(stats["prompt_eval_count"] / seconds, 1),
        "write_tps": round(stats["eval_count"] / seconds, 1),
        "total_s": round(seconds, 1),
    }
