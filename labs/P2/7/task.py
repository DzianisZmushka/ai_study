"""Rights and updates. AI compares only the texts: a change of rights is not noticed, and the check of leaks trusts the labels.

plan(old, docs, settings, digest): old is what the index knows, {name: {"hash", "settings", "title", "access", "date", "replaced_by"}}.
docs is the folder now, [{"name", "title", "access", "date", "replaced_by", "text"}]. digest(doc) is the fingerprint of the title and
the text, settings is the name of the model and of the way of cutting. Returns lists of names, each sorted:
{"embed": new documents, a changed fingerprint or changed settings: count the vectors again,
 "close": those of "embed" that were in the index and got another access: the index hides them until the new text is ready,
          otherwise the old text would be seen under the new rights, or the new rights would wait for the vectors,
 "meta": the fingerprint and the settings are the same, but access, date or replaced_by changed: no vectors needed,
 "delete": known to the index, but not in the folder,
 "same": nothing to do}
Every document of docs is in exactly one of embed, meta, same.

audit(find, probes, users): find(question, user) → pieces [{"doc", "access", "text"}]. probes are [{"question", "access", "secret"}]:
a question about a closed document, its group and a piece of the closed text. users are {user: {"groups": [...]}}.
For every user who is NOT in the group of the probe the question is asked. A leak is a piece with an access that the user does
not have, or a piece of any access with the secret in its text (somebody copied it into an open document).
Returns sorted [(user, question, doc)] without repeats.
"""
from collections.abc import Callable


def plan(old: dict[str, dict], docs: list[dict], settings: str, digest: Callable[[dict], str]) -> dict[str, list[str]]:
    names = {d["name"] for d in docs}
    changed = [d["name"] for d in docs if d["name"] not in old or old[d["name"]]["hash"] != digest(d)]
    return {"embed": changed, "close": [], "meta": [], "delete": [n for n in old if n not in names], "same": sorted(names - set(changed))}


def audit(find: Callable[[str, str], list[dict]], probes: list[dict], users: dict[str, dict]) -> list[tuple[str, str, str]]:
    leaks = []
    for user, card in users.items():
        for probe in probes:
            for piece in find(probe["question"], user):
                if piece["access"] not in card["groups"]:
                    leaks.append((user, probe["question"], piece["doc"]))
    return leaks
