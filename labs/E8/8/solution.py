from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor


def brief(job: dict) -> str:
    for field in ("goal", "inputs", "result"):
        if not job.get(field):
            raise ValueError(f"{field}: a sub-agent cannot ask, the field is required")
    lines = [f"Цель: {job['goal']}", "Дано:", *[f"- {x}" for x in job["inputs"]], f"Верни: {job['result']}"]
    if job.get("limits"):
        lines += ["Ограничения:", *[f"- {x}" for x in job["limits"]]]
    return "\n".join(lines)


def run_team(jobs: list[dict], worker: Callable[[str], str], workers: int = 3, limit: int = 400) -> list[dict]:
    def one(job: dict) -> dict:
        try:
            text = worker(brief(job))
        except Exception as error:
            return {"goal": job.get("goal"), "ok": False, "error": f"{type(error).__name__}: {error}"}
        return {"goal": job["goal"], "ok": True, "result": text if len(text) <= limit else text[:limit] + "… [обрезано]"}

    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(one, jobs))
