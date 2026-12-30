import re


def refused(answer: str) -> bool:
    return "в документах этого нет" in answer.lower() and not re.search(r"\[\d+\]", answer)


def decide(question: str, found: list[dict], answer: str, problems: list[str], least: float) -> dict:
    if not found or max(f["score"] for f in found) < least:
        return {"show": False, "reason": "не найдено"}
    if refused(answer):
        return {"show": False, "reason": "модель не нашла ответа"}
    if problems:
        return {"show": False, "reason": "не подтверждено: " + "; ".join(problems)}
    return {"show": True, "reason": ""}


def message(decision: dict, answer: str, found: list[dict]) -> str:
    if decision["show"]:
        return answer
    names = list(dict.fromkeys(f["doc"] for f in sorted(found, key=lambda f: -f["score"])))[:2]
    near = f" Похожее по теме: {', '.join(names)}." if names else ""
    return f"Точного ответа в документах не нашлось.{near} Я передам специалисту, он ответит."


def _share(rows: list[dict], good) -> float | None:
    return sum(map(good, rows)) / len(rows) if rows else None


def rates(rows: list[dict]) -> dict:
    known, unknown = [r for r in rows if r["has_answer"]], [r for r in rows if not r["has_answer"]]
    return {"answered": _share(known, lambda r: r["shown"] and r["right"]),
            "wrong": _share([r for r in rows if r["shown"]], lambda r: not r["right"]),
            "false_refusal": _share(known, lambda r: not r["shown"]), "caught": _share(unknown, lambda r: not r["shown"])}
