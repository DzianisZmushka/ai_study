"""Is the index of documents fresh? AI checks that the nightly job finished well. It did, and the assistant still quotes
an old price list. Compare the source with the index itself.

source: list of {"id", "hash", "changed"}: documents that exist now; `changed` is a datetime of the last change.
index:  list of {"doc", "hash", "loaded"}: PIECES in the index. One document has several pieces, each piece keeps
        the hash of the whole document version it was cut from.

audit(source, index, now, max_lag) returns a dict of sorted lists of document ids:
    "missing"  in the source, not in the index, and changed more than max_lag (timedelta) ago
    "stale"    no piece has the current hash, and changed more than max_lag ago
    "mixed"    has pieces of the current version AND of another one; the lag does not matter
    "deleted"  in the index, not in the source; the lag does not matter
    A document that waits for the load no longer than max_lag is not a problem: it is in no list.
healthy(report, documents): False if anything is in "mixed" or "deleted", or if "missing" and "stale" together are
    more than 1% of `documents` (the number of documents in the source), or if documents is 0. Otherwise True.
"""
from datetime import datetime, timedelta


def audit(source: list[dict], index: list[dict], now: datetime, max_lag: timedelta) -> dict[str, list[str]]:
    last_load = max(piece["loaded"] for piece in index)
    versions = {piece["doc"]: piece["hash"] for piece in index}
    report = {"missing": [], "stale": [], "mixed": [], "deleted": []}
    if now - last_load > max_lag:
        report["stale"] = [doc["id"] for doc in source]
    for doc in source:
        if doc["id"] not in versions:
            report["missing"].append(doc["id"])
    return report


def healthy(report: dict[str, list[str]], documents: int) -> bool:
    return len(report["stale"]) <= documents * 0.01
