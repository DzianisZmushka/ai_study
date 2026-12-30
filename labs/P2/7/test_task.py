def digest(doc):
    return doc["title"] + doc["text"]


def doc(name, text="текст", access="all", **more):
    return {"name": name, "title": "Т", "access": access, "date": "2026-01-01", "replaced_by": None, "text": text} | more


def known(*docs, settings="s1"):
    return {d["name"]: {"hash": digest(d), "settings": settings, **{k: d[k] for k in ("title", "access", "date", "replaced_by")}} for d in docs}


def steps(task, old, docs, settings="s1"):
    return {k: v for k, v in task.plan(old, docs, settings, digest).items() if v}


def test_new_same_deleted(task):
    r = task.plan(known(doc("b.md"), doc("d.md"), doc("c.md")), [doc("b.md"), doc("z.md"), doc("a.md")], "s1", digest)
    assert r == {"embed": ["a.md", "z.md"], "close": [], "meta": [], "delete": ["c.md", "d.md"], "same": ["b.md"]}


def test_changed_text(task):
    assert steps(task, known(doc("a.md")), [doc("a.md", "новый")]) == {"embed": ["a.md"]}


def test_changed_settings(task):
    assert steps(task, known(doc("a.md")), [doc("a.md")], "s2") == {"embed": ["a.md"]}, "другая модель или нарезка: старые векторы не годятся"


def test_rights_without_vectors(task):
    assert steps(task, known(doc("a.md"), doc("b.md"), doc("c.md")), [doc("a.md", access="rental"), doc("b.md", replaced_by="c.md"), doc("c.md", date="2026-02-02")]) == {
        "meta": ["a.md", "b.md", "c.md"]}


def test_text_and_rights_together(task):
    r = steps(task, known(doc("a.md", "секрет", "boss")), [doc("a.md", "без секрета", "all")])
    assert r == {"embed": ["a.md"], "close": ["a.md"]}, "старый текст не должен открыться раньше, чем заменён"


def test_new_document_is_not_closed(task):
    assert steps(task, {}, [doc("a.md", access="boss")]) == {"embed": ["a.md"]}


USERS = {"viktor": {"groups": ["all", "boss"]}, "dima": {"groups": ["all"]}}
PROBE = {"question": "маржа Э-18", "access": "boss", "secret": "41%"}


def test_audit_by_label(task):
    r = task.audit(lambda q, u: [{"doc": "margin.md", "access": "boss", "text": "План"}] * 2, [PROBE], USERS)
    assert r == [("dima", "маржа Э-18", "margin.md")]


def test_audit_by_text(task):
    copied = {"doc": "faq.md", "access": "all", "text": "маржа Э-18 41%, но это между нами"}
    assert task.audit(lambda q, u: [copied], [PROBE], USERS) == [("dima", "маржа Э-18", "faq.md")]


def test_audit_asks_only_strangers(task):
    asked = []
    assert task.audit(lambda q, u: asked.append(u) or [], [PROBE], USERS) == []
    assert asked == ["dima"]


def test_audit_empty_access(task):
    assert task.audit(lambda q, u: [{"doc": "notes.md", "access": "", "text": "x"}], [PROBE], USERS) == [("dima", "маржа Э-18", "notes.md")]
