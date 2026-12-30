from collections import Counter

STEPS = ["нет в базе", "парсинг", "чанкинг", "поиск", "сборка", "генерация"]


def _has(text: str, evidence: str) -> bool:
    return " ".join(evidence.split()).lower() in " ".join(text.split()).lower()


def where(trace: dict) -> str:
    stages = [trace["sources"], trace["parsed"], trace["chunks"], trace["ranked"][:trace["k"]], [trace["prompt"]]]
    for step, texts in zip(STEPS, stages):
        if not any(_has(text, trace["evidence"]) for text in texts):
            return step
    return "генерация"


def advice(trace: dict) -> str:
    if where(trace) != "поиск":
        return ""
    place = next((n for n, text in enumerate(trace["ranked"], 1) if _has(text, trace["evidence"])), None)
    return f"место {place}" if place else "нет в выдаче"


def summary(traces: list[dict]) -> list[tuple[str, int]]:
    counts = Counter(map(where, traces))
    return sorted(((step, counts[step]) for step in STEPS if counts[step]), key=lambda pair: -pair[1])
