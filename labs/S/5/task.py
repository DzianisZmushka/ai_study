"""AI wrote this function. It must keep the newest version of every ticket.

Real exports are dirty: the same ticket appears as "SUP-104", " sup-104 " and "SUP 104".
"""


def newest_tickets(rows: list[dict]) -> list[dict]:
    newest = {}
    for row in rows:
        key = row["id"].strip()
        newest[key] = row
    return list(newest.values())
