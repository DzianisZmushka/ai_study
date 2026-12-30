import pytest

GOOD = """# Счета и накладные
## Задача
Марина вбивает 80 документов в день.
## Результаты на 40 документах
Без человека прошли 18 из 40 (45%). НДС 20% считает сам документ.
## Как запустить за 5 минут
```bash
# a comment with 100% and TODO, not a heading
cat [x](nothing.md)
```
## Как устроено
Смотри [постановку](docs/problem.md#acceptance) и ![экран](docs/my%20screen.png), [Ollama](https://ollama.com), [выше](#задача).
## Ограничения
Данные синтетические.
"""


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "project"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "problem.md").touch()
    (root / "docs" / "my screen.png").touch()
    (tmp_path / "secret.md").touch()
    return root


def test_a_good_readme(task, folder):
    assert task.check(GOOD, folder) == []


def test_sections_are_headings(task, folder):
    text = GOOD.replace("## Ограничения", "Ограничения").replace("## Задача", "## О проекте\nЗадача такая.")
    assert task.check(text, folder) == ["нет раздела: задача", "нет раздела: ограничения"]


def test_a_heading_inside_code_does_not_count(task, folder):
    text = GOOD.replace("## Ограничения\n", "```\n## Ограничения\n```\n")
    assert task.check(text, folder) == ["нет раздела: ограничения"]


def test_every_percent_needs_its_sample(task, folder):
    text = GOOD + "\n  Точность 98%  \nСумма верна в 99,5 % случаев\nВерны 40 из 40, это 100%\n"
    assert task.check(text, folder) == ["процент без выборки: Точность 98%", "процент без выборки: Сумма верна в 99,5 % случаев"]


def test_a_tax_does_not_hide_a_result(task, folder):
    assert task.check(GOOD + "НДС 20% найден в 97%\n", folder) == ["процент без выборки: НДС 20% найден в 97%"]


def test_broken_links(task, folder):
    text = GOOD + "[а](docs/a.md) и [б](b.md), ещё раз [а](docs/a.md)\n![в](docs/problem.md)\n"
    assert task.check(text, folder) == ["битая ссылка: docs/a.md", "битая ссылка: b.md"]


def test_a_link_out_of_the_repository(task, folder):
    assert task.check(GOOD + "[план](../secret.md)\n", folder) == ["битая ссылка: ../secret.md"]


def test_placeholders(task, folder):
    assert task.check(GOOD + "FIXME\nTODO: сканы, TODO: экран\n", folder) == ["заглушка: TODO", "заглушка: FIXME"]


def test_order(task, folder):
    text = GOOD.replace("## Задача\n", "") + "[а](a.md) TODO\nТочность 98%\n"
    assert task.check(text, folder) == ["нет раздела: задача", "процент без выборки: Точность 98%", "битая ссылка: a.md", "заглушка: TODO"]
