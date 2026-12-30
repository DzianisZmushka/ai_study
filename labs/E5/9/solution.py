import hashlib


def online(sessions: list[dict]) -> dict:
    seen = [s for s in sessions if s["shown"]]
    if not seen:
        raise ValueError("no answers were shown")
    ratings = [s["rating"] for s in seen if s["rating"] is not None]
    likes = ratings.count(1)
    return {
        "accepted": sum(s["sent"] and s["edited"] <= 0.1 for s in seen) / len(seen),
        "escalated": sum(s["asked_human"] for s in seen) / len(seen),
        "rated": len(ratings) / len(seen),
        "likes": likes / len(ratings) if ratings else None,
        "likes_low": likes / len(seen),
    }


def group(user: str, test: str) -> str:
    number = int(hashlib.sha256(f"{test}:{user}".encode()).hexdigest(), 16)
    return "B" if number % 2 else "A"
