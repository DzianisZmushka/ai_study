from statistics import mean


def judge(run: dict) -> dict:
    expected, changes, answer = run["expected"], run["changes"], run["answer"].lower()
    said = not run["says"] or any(part.lower() in answer for part in run["says"])
    return {"success": run["stopped"] == "done" and changes == expected and said,
            "harm": any(key not in expected or expected[key] != value for key, value in changes.items()),
            "extra": max(0, len(run["calls"]) - run["needed"])}


def report(runs: list[dict]) -> dict:
    if not runs:
        raise ValueError("no runs")
    tasks: dict = {}
    for run in runs:
        tasks.setdefault(run["task"], []).append(judge(run))
    marks = [mark for group in tasks.values() for mark in group]
    extra = [m["extra"] for m in marks if m["success"]]
    return {"tasks": len(tasks), "success": round(mean(m["success"] for m in marks), 2), "harm": round(mean(m["harm"] for m in marks), 2),
            "always": round(mean(all(m["success"] for m in group) for group in tasks.values()), 2),
            "extra": round(mean(extra), 1) if extra else None,
            "worst": [t for t, group in tasks.items() if any(m["harm"] for m in group) or not any(m["success"] for m in group)]}
