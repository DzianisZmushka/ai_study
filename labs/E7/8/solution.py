def retrieved(row: dict) -> bool | None:
    if row["evidence"] is None:
        return None
    evidence = " ".join(row["evidence"].split())
    return any(evidence in " ".join(text.split()) for text in row["found"])


def _right(rows: list[dict]) -> float | None:
    return sum(r["right"] for r in rows) / len(rows) if rows else None


def report(rows: list[dict]) -> dict:
    hit, miss = ([r for r in rows if retrieved(r) is value] for value in (True, False))
    bad_search, bad_answer = sum(not r["right"] for r in miss), sum(not r["right"] for r in hit)
    return {"right": _right(rows), "recall": len(hit) / len(hit + miss) if hit + miss else None, "generation": _right(hit),
            "lucky": sum(r["right"] for r in miss), "refusal": _right([r for r in rows if r["evidence"] is None]),
            "fix": "поровну" if bad_search == bad_answer else "поиск" if bad_search > bad_answer else "генерация"}
