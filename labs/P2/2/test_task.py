import pytest

LONG = "Сутки проката — 24 часа с минуты, когда подписан акт."


def broken(path):
    raise OSError("битый файл")


READERS = {".md": lambda path: path.read_text(encoding="utf-8"), ".pdf": broken}


@pytest.fixture
def make(tmp_path):
    def build(register, files):
        head = "file,title,access,date,replaced_by\n"
        (tmp_path / "register.csv").write_text(head + "\n".join(register), encoding="utf-8")
        for name, text in files.items():
            (tmp_path / name).write_text(text, encoding="utf-8")
        return tmp_path
    return build


def test_good_folder(task, make):
    r = task.load_corpus(make(["a.md,Правила,all,2026-01-01,"], {"a.md": f"\n{LONG}\n"}), READERS)
    assert r == {"docs": [{"name": "a.md", "title": "Правила", "access": "all", "date": "2026-01-01", "replaced_by": None, "text": LONG}], "problems": []}


def test_file_outside_the_register_is_closed(task, make):
    r = task.load_corpus(make([], {"notes.md": LONG}), READERS)
    assert r["problems"] == [("notes.md", "нет в реестре")]
    assert r["docs"] == [{"name": "notes.md", "title": "notes", "access": "", "date": "", "replaced_by": None, "text": LONG}]


def test_empty_access_stays_empty(task, make):
    r = task.load_corpus(make(["a.md,А,,2026-01-01,"], {"a.md": LONG}), READERS)
    assert r["docs"][0]["access"] == "", "доступ забыли заполнить: это не значит «можно всем»"
    assert r["problems"] == [("a.md", "доступ не указан")]


def test_bad_files_do_not_stop_the_rest(task, make):
    folder = make(["a.pdf,А,all,2026-01-01,", "b.md,Б,all,2026-01-01,", "c.docx,В,all,2026-01-01,", "d.md,Г,all,2026-01-01,", "e.md,Д,all,2026-01-01,"],
                  {"a.pdf": "x", "b.md": "Стр. 1 из 1", "c.docx": "x", "d.md": LONG})
    r = task.load_corpus(folder, READERS)
    assert r["problems"] == [("a.pdf", "не прочитан: битый файл"), ("b.md", "нет текста"), ("c.docx", "не прочитан: тип .docx"), ("e.md", "файла нет")]
    assert [d["name"] for d in r["docs"]] == ["d.md"]


def test_registered_file_wins_over_its_copy(task, make):
    r = task.load_corpus(make(["z.md,Правила,all,2026-01-01,"], {"a (копия).md": LONG.replace(" ", "\n"), "z.md": LONG}), READERS)
    assert ([d["name"] for d in r["docs"]], r["problems"]) == (["z.md"], [("a (копия).md", "копия z.md")])


def test_wrong_replacement(task, make):
    r = task.load_corpus(make(["a.md,А,all,2026-01-01,b.md"], {"a.md": LONG}), READERS)
    assert r["problems"] == [("a.md", "замены нет: b.md")] and r["docs"][0]["replaced_by"] == "b.md"


def test_two_valid_versions(task, make):
    register = ["new.md,Доставка,all,2026-03-01,", "old.md,Доставка,all,2025-02-10,", "older.md,Доставка,all,2024-02-10,new.md"]
    r = task.load_corpus(make(register, {"new.md": LONG + "1", "old.md": LONG + "2", "older.md": LONG + "3"}), READERS)
    assert r["problems"] == [("old.md", "возможно, устарел: new.md")]
    assert [d["replaced_by"] for d in r["docs"]] == [None, None, "new.md"], "решает человек, метку не меняем"


def test_newest_of_three_versions(task, make):
    register = [f"{name}.md,Доставка,all,{year}-02-10," for name, year in (("a", 2024), ("b", 2026), ("c", 2025))]
    r = task.load_corpus(make(register, {f"{name}.md": LONG + name for name in "abc"}), READERS)
    assert r["problems"] == [("a.md", "возможно, устарел: b.md"), ("c.md", "возможно, устарел: b.md")]


def test_replaced_version_is_not_newer(task, make):
    register = ["a.md,Доставка,all,2024-02-10,", "b.md,Доставка,all,2025-02-10,c.md", "c.md,Доставка и сборка,all,2026-02-10,"]
    r = task.load_corpus(make(register, {f"{name}.md": LONG + name for name in "abc"}), READERS)
    assert r["problems"] == [], "b.md сам заменён, сравнивать с ним нечего"


def test_several_reasons(task, make):
    r = task.load_corpus(make(["new.md,old,all,2026-01-01,"], {"new.md": LONG + "1", "old.md": LONG + "2"}), READERS)
    assert r["problems"] == [("old.md", "возможно, устарел: new.md"), ("old.md", "нет в реестре")]


def test_copy_has_one_reason(task, make):
    r = task.load_corpus(make([], {"a.md": LONG, "b.md": LONG}), READERS)
    assert r["problems"] == [("a.md", "нет в реестре"), ("b.md", "копия a.md")]
