def row(id, updated, status):
    return {"id": id, "updated": updated, "status": status}


def test_different_tickets_are_kept(task):
    rows = [row("SUP-104", "2025-03-01", "open"), row("SUP-105", "2025-03-01", "open")]
    assert len(task.newest_tickets(rows)) == 2


def test_spelling_of_id_does_not_matter(task):
    rows = [row("SUP-104", "2025-03-01", "open"), row(" sup-104 ", "2025-03-02", "waiting"),
            row("SUP 104", "2025-03-03", "closed")]
    assert [r["status"] for r in task.newest_tickets(rows)] == ["closed"]


def test_date_decides_not_position(task):
    rows = [row("SUP-104", "2025-03-05", "closed"), row("SUP-104", "2025-03-01", "open")]
    assert [r["status"] for r in task.newest_tickets(rows)] == ["closed"]
