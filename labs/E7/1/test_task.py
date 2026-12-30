import pytest

DOCS = {"возврат.md": "Возврат машины 14 дней\nВозврат зёрен 7 дней", "чистка.md": "Чистка раз в месяц"}
WORDS = ["возврат", "машин", "зёрен", "чистка"]


class Embed:
    def __init__(self):
        self.calls = 0

    def __call__(self, texts):
        self.calls += 1
        # different lengths of vectors: a long text must not win
        return [[(w in t.lower()) * len(t) + 0.01 for w in WORDS] for t in texts]


def make(task, **params):
    prompts = []
    rag = task.Rag(DOCS, Embed(), lambda prompt: prompts.append(prompt) or "14 дней", **params)
    return rag, prompts


def test_cut(task):
    assert task.cut("ab\ncd\nef", 5) == ["ab\ncd", "ef"]
    assert task.cut("длинная строка\nя", 5) == ["длинная строка", "я"]
    assert task.cut("а\n\n\n", 2)[0].strip() == "а" and task.cut("\n \n", 5) == []


def test_one_call_for_documents(task):
    rag, _ = make(task, size=30)
    assert rag.embed.calls == 1


def test_find(task):
    rag, _ = make(task, size=25, k=2)
    found = rag.find("чистка")
    assert found[0]["doc"] == "чистка.md" and len(found) == 2
    assert found[0]["score"] == pytest.approx(1, abs=0.01)


def test_prompt(task):
    rag, prompts = make(task, size=25, k=2)
    rag.answer("возврат машины?")
    [prompt] = prompts
    assert task.PROMPT in prompt and "14 дней" in prompt and "возврат.md" in prompt
    assert prompt.rstrip().endswith("возврат машины?")


def test_sources(task):
    rag, _ = make(task, size=25, k=3)
    result = rag.answer("возврат")
    assert result == {"answer": "14 дней", "sources": ["возврат.md", "чистка.md"]}
