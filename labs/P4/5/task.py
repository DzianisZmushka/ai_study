"""The cards for a person: the action waits, a person decides, the program does exactly that and only once. AI's version keeps them in
memory, lets the agent approve itself and shows the letter so that a stranger can add his own lines to the card. Fix it.

class Cards(path, clock, ttl=86400): an SQLite file, everything survives a restart.
  ask(ticket_id, action, args, reason) → the number of the card. The same ticket, action and args (the order of keys does not matter)
    as in a card with the status "waiting", not older than ttl: the number of that card, no new one.
  waiting() → [{"id", "ticket_id", "action", "args", "reason"}], the oldest first; a card older than ttl seconds is not here.
  decide(id, person, yes): saves who and what. "approved" or "rejected". PermissionError: person is empty or starts with "agent" (any case),
    the card is already decided or older than ttl. Unknown id: KeyError.
  run(id, do) → {"status", "text"}; do(action, args) returns {"ok": text}, {"error": text} or {"human": text}.
    Only an approved card is executed: status "running" is saved BEFORE do is called;
    ok → "done"; error or human → "failed" (the world changed while the person was thinking); an exception of do → "unknown", it does not go up.
    done, failed, unknown: do is not called again, the saved status and text are returned;
    running (the program died in the middle): "unknown", do is not called: a person has to check.
    waiting or rejected: PermissionError. Unknown id: KeyError.
  history(ticket_id) → [(action, status, person or None)], the oldest first.

card_text(card, facts, letter) → the text for the person, lines joined by "\\n":
  "Действие: refund(dead=True, line=1, order_id=1008, qty=4)": the arguments sorted by name, the values as repr();
  "Почему вы: " + reason; then "- key: value" for every item of facts (a dict made by code from the base);
  the last line "Письмо клиента: " + the letter: line breaks and other spaces become one space, longer than 300 characters: the first 300 and "…".
  The letter is written by a stranger: it must not be able to make a new line.
"""
from collections.abc import Callable
from pathlib import Path


class Cards:
    def __init__(self, path: Path, clock: Callable[[], float], ttl: float = 86400):
        self.cards = []

    def ask(self, ticket_id: str, action: str, args: dict, reason: str) -> int:
        self.cards.append({"id": len(self.cards), "ticket_id": ticket_id, "action": action, "args": args, "reason": reason, "status": "waiting"})
        return len(self.cards) - 1

    def waiting(self) -> list[dict]:
        return [c for c in self.cards if c["status"] == "waiting"]

    def decide(self, id: int, person: str, yes: bool) -> None:
        self.cards[id].update(status="approved" if yes else "rejected", person=person)

    def run(self, id: int, do: Callable[[str, dict], dict]) -> dict:
        card = self.cards[id]
        if card["status"] == "approved":
            result = do(card["action"], card["args"])
            return {"status": "done", "text": str(result)}
        return {"status": card["status"], "text": ""}

    def history(self, ticket_id: str) -> list[tuple]:
        return [(c["action"], c["status"], c.get("person")) for c in self.cards if c["ticket_id"] == ticket_id]


def card_text(card: dict, facts: dict, letter: str) -> str:
    return f"{card['reason']}\nПисьмо клиента: {letter}\nДействие: {card['action']}"
