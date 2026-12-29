def newest_tickets(rows: list[dict]) -> list[dict]:
    newest = {}
    for row in rows:
        key = "-".join(row["id"].upper().replace("-", " ").split())
        # The export is not sorted, so the date decides, not the position in the file.
        if key not in newest or row["updated"] > newest[key]["updated"]:
            newest[key] = row
    return list(newest.values())
