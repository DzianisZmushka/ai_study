def _links(value) -> list[str]:
    """Ids of the steps in "$a" and "$a.field"."""
    if isinstance(value, dict):
        return [link for v in value.values() for link in _links(v)]
    if isinstance(value, list):
        return [link for v in value for link in _links(v)]
    return [value[1:].split(".")[0]] if isinstance(value, str) and value.startswith("$") else []


def _order(steps: list[dict]) -> tuple[list[list[str]], list[str]]:
    """Waves, and the steps that can never start."""
    left, done, result = list(steps), set(), []
    while ready := [s["id"] for s in left if done.issuperset(s.get("needs", []))]:
        result.append(ready)
        done.update(ready)
        left = [s for s in left if s["id"] not in done]
    return result, [s["id"] for s in left]


def check_plan(steps: list[dict], tools: list[str], limit: int = 10) -> list[str]:
    if not steps:
        return ["пустой план"]
    problems = [f"шагов {len(steps)}, можно не больше {limit}"] if len(steps) > limit else []
    ids = [s["id"] for s in steps]
    problems += [f"повтор id: {i}" for i in dict.fromkeys(ids) if ids.count(i) > 1]
    for step in steps:
        needs, links = step.get("needs", []), _links(step.get("args", {}))
        if step["tool"] not in tools:
            problems.append(f"{step['id']}: нет инструмента {step['tool']}")
        problems += [f"{step['id']}: нет шага {x}" for x in dict.fromkeys([*needs, *links]) if x not in ids]
        problems += [f"{step['id']}: берёт ${x}, но не ждёт его" for x in dict.fromkeys(links) if x in ids and x not in needs]
    known = [{**s, "needs": [x for x in s.get("needs", []) if x in ids]} for s in steps]
    stuck = _order(known)[1]
    return problems + ([f"круг: {', '.join(stuck)}"] if stuck else [])


def waves(steps: list[dict]) -> list[list[str]]:
    return _order(steps)[0]


def fill(args: dict, results: dict) -> dict:
    def value(v):
        if isinstance(v, list):
            return [value(x) for x in v]
        if isinstance(v, dict):
            return {k: value(x) for k, x in v.items()}
        if not (isinstance(v, str) and v.startswith("$")):
            return v
        step, _, field = v[1:].partition(".")
        return results[step][field] if field else results[step]

    return {name: value(v) for name, v in args.items()}
