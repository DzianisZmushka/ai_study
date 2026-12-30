"""AI made a dashboard: "95% of the ratings are likes, the assistant is excellent". Fix the numbers.

A session: {"user": str, "shown": bool, "rating": 1 | -1 | None, "edited": share of the text changed from 0 to 1,
"sent": bool, "asked_human": bool}. shown=False means that the assistant's answer never appeared.

online(sessions) returns, only for the sessions with shown=True:
- "accepted": share where the answer was sent with edited <= 0.1;
- "escalated": share where the user asked for a person;
- "rated": share with a rating;
- "likes": share of likes among the rated, None if there are no ratings;
- "likes_low": the share of likes if everyone who gave no rating is unhappy.
Nobody has seen an answer: ValueError.

group(user, test): "A" or "B" for the user, always the same for the same user and test, about half and half; for
another test the split is different. Use sha256 of f"{test}:{user}": an even number means "A".
"""
import random


def online(sessions: list[dict]) -> dict:
    ratings = [s["rating"] for s in sessions if s["rating"]]
    likes = ratings.count(1) / len(ratings)
    return {"accepted": sum(s["sent"] for s in sessions) / len(sessions), "escalated": 0,
            "rated": len(ratings) / len(sessions), "likes": likes, "likes_low": likes}


def group(user: str, test: str) -> str:
    return random.choice("AB")
